from AppKit import *
from pathlib import Path
import subprocess
import requests
from Foundation import NSTimer
import re


# will use a databae (offline) to cache lyrics when no connection
import sqlite3

import signal



signal.signal(signal.SIGINT, signal.SIG_DFL)


# track_name/artist_name/duration (in int)
base_url = "https://lrclib.net/api/get"


app = NSApplication.sharedApplication()
app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)


# get the python file path  and replace it with the data song script
script_path = Path(__file__).resolve().with_name("song_data.scpt")


# new folder created and its parents folder in case
cache_dir = Path.home().joinpath("Library/Caches/LyricsHud")
cache_dir.mkdir(parents=True, exist_ok=True)

cache_file = cache_dir / "lyrics_cache.db"

# connect to the db (file no real internet connection)
# if theres no file, create one via connect

db = sqlite3.connect(cache_file)
db.execute("""CREATE TABLE IF NOT EXISTS lyrics (\
            artist TEXT,\
            track TEXT,\
            lyric TEXT,\
            PRIMARY KEY (artist,track)\
                )""")

count = db.execute("SELECT COUNT(*) FROM lyrics").fetchone()[0]

print("Cache file exist : ", cache_file.exists())
print("Cache file path : ", cache_file)
print("Cache songs : ", count)
size_cache = cache_file.stat().st_size
print("Cache size: %s bytes (%.2f Mbytes)" % (size_cache, size_cache/1000000))

# forgot to add a verification when first use otherwise ValueError 
if count:
    print("Bytes/song average : %s bytes" % int(size_cache/count))


# !!! compatibility with Spotify now

song_script = """

tell application "System Events"
    set musicRunning to (name of processes) contains "Music"
    set spotifyRunning to (name of processes) contains "Spotify"
end tell

-- xxxRunning check if the app is running
-- one by one
if musicRunning then
    set targetApp to "Music"
else if spotifyRunning then
    set targetApp to "Spotify"
    
else 
    return "stopped"
end if


-- when both apple Music and spotify are running
--    check which one is playing
using terms from application "Music"
if musicRunning and spotifyRunning then

    set spotifyName to "Spotify"
        
    tell application "Music" to set musicPlaying to (player state is playing)
    tell application spotifyName to set spotifyPlaying to (player state is playing)
    
    if spotifyPlaying and not musicPlaying then set targetApp to "Spotify"
end if

tell application targetApp
if player state is stopped then return "stopped"
	set trackName to name of current track
	set artistName to artist of current track
	set albumName to album of current track
	set durationLength to duration of current track
    if targetApp is "Spotify" then set durationLength to durationLength / 1000
	set positionTime to player position
	set playState to player state as string
end tell
end using terms from

return trackName & "||" & artistName & "||" & albumName & "||" & durationLength & "||" & positionTime & "||" & playState
"""


def get_song():
    song_info = []
    try:
        # check_output return des bytes donc besoin de text=True pour avoir format utf-8
        # dont forget to split to take off the \n at the end of every text returned
        song_data = subprocess.run(["osascript", "-e", song_script], text=True, capture_output=True, timeout=5).stdout
        
        #print(song_data.stdout)
        song_data = song_data.strip()

        # catch error in case the script return smt wrong or an error or timeout
    except subprocess.CalledProcessError:
        return None
    except subprocess.TimeoutExpired:
        return None

    # security in case the player (applemusic) isnt started or bad output format
    if song_data == "stopped" or "||" not in song_data:
        return None

    # split the list given back
    track, artist, album, duration, pos, state = song_data.split("||")
    if "kPSP" in state:
        state = "playing"
    else:
        state = "paused"

    # every variable returned is a str so we need to convert
    pos = float(pos.replace(",", "."))
    duration = float(duration.replace(",", "."))

    song_info = track, artist, album, duration, pos, state

    return song_info


# print(get_song())


def fetch_lyrics(song):
    """
    fetch either lyrics via internet or cache
    cache run first, then fallback to internet search
    """

    track, artist = song[0], song[1]

    # sqlite use ? to placeholder
    lyr = db.execute(
        "SELECT lyric FROM lyrics WHERE artist = ? AND track = ?", (artist, track)
    ).fetchone()
    if lyr is not None and lyr[0]:
        print("Song found in cache : %s - %s" % (track, artist))
        return lyr[0], None

    params = {
        "track_name": song[0],
        "artist_name": song[1],
        "album_name": song[2],
        "duration": int(round(song[3])),
    }

    if song == None:
        raise ValueError

    # print("\n\nparameters",params)
    # adding a timeout in case of failure on reaching server/no wifi
    # and error
    try:
        res = requests.get(base_url, params=params, timeout=5)
        lyrics = res.json().get("syncedLyrics")
    except requests.exceptions.Timeout:
        return None, "Connection timed out"
    except requests.exceptions.ConnectionError:
        return None, "No internet"
    except Exception:
        return None, "Lyrics error"
    
    if lyrics: 
        with db:
            db.execute(
                """INSERT OR REPLACE INTO lyrics VALUES (?,?,?)""", (artist, track, lyrics)
            )
            print("Song added to cache : %s - %s" % (track, artist))
    return lyrics, None


r"""
For regex:
    ^   : for start of the text
    \ d  : for decimal numbers so 0-9
    {X} : for numbers of times it should be written
    $   : for end of the text
    ()  : for what will be 'examined'
    []  : for matching the character inside
    +   : for one or more times
    ?   : for matching
    \b  : for starting at numbers/words
"""

# start at a number, look for minutes first, include the : then look for seconds/millis
# correcting the regex expression that was partly working
time_exp = re.compile(r"\b\d{2}:[0-5]\d(?:\.\d{2})?\b")


# need to convert lrc times to system player time
def lrc_to_time(timestamp) -> float:
    minutes, seconds = timestamp.split(":")
    return int(minutes) * 60 + float(seconds)


# print(lrc_to_time(time))





def match_lyrics(lyrics, actual_time):
    whole_lyrics = lyrics.splitlines()
    current_lyric = ""
    previous_lyric = ""
    next_lyric = ""
    for line in whole_lyrics:
        # match is the regex to look for the expression we need in a line
        match = time_exp.search(line)

        if match:
            time = match.group()
            clean_lyric = line.replace(f"[{time}]", "")

            if actual_time >= lrc_to_time(time):
                previous_lyric = current_lyric
                current_lyric = clean_lyric

            else:
                next_lyric = clean_lyric
                break

            # print(clean_lyric)
        # print(time)
    return previous_lyric, current_lyric, next_lyric


# print(match_lyrics(lyrics, actual_time))
# for i in match_lyrics(lyrics, actual_time):
#    print(i)


# make boxes (base size is 48) maybe settings to change size
def make_lyrics(lyric, size=18):

    label = NSTextField.labelWithString_(lyric)  # include text into the box
    label.setPreferredMaxLayoutWidth_(350)
    label.setFont_(NSFont.systemFontOfSize_(size))  # size text
    label.setTextColor_(
        NSColor.colorWithWhite_alpha_(1.0, 0.7)
    )  # color text and opacity
    label.setAlignment_(NSTextAlignmentCenter)  # align text
    return label


# -------- TEST/DEBUG LINES --------

# actual_time = song[4]

# unpack the lyrics to variable
# previous_lyric, current_lyric, next_lyric = match_lyrics(lyrics, actual_time)

# -------- --------------- --------


# create the object for the window
win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
    NSMakeRect(1150, 900, 500, 160),
    NSWindowStyleMaskBorderless,
    NSBackingStoreBuffered,
    False,
)

# set the windows as an grabbable so you can place it anywhere you want !
win.setMovableByWindowBackground_(True)

# make the boxes once
lyrics_boxes = [make_lyrics("") for _ in range(3)]

current_box = lyrics_boxes[1]

current_box.setFont_(NSFont.boldSystemFontOfSize_(32))
current_box.setTextColor_(NSColor.colorWithWhite_alpha_(1.0, 1.0))

# settings of the boxes stack
stack = NSStackView.stackViewWithViews_(lyrics_boxes)
stack.setOrientation_(NSUserInterfaceLayoutOrientationVertical)
stack.setAlignment_(NSLayoutAttributeCenterX)  # set how boxes should be aligned
stack.setSpacing_(15)  # Vertical gap between boxes

wcv = win.contentView()
stack.setFrame_(wcv.bounds())  # gives to the stacks the same setting of window


wcv.addSubview_(stack)  # add the stack to the window app

# help to center both lyrics and the window boxes (had some irregularities before)
stack.setTranslatesAutoresizingMaskIntoConstraints_(False)
NSLayoutConstraint.activateConstraints_(
    [
        stack.leadingAnchor().constraintEqualToAnchor_(wcv.leadingAnchor()),
        stack.trailingAnchor().constraintEqualToAnchor_(wcv.trailingAnchor()),
        stack.centerYAnchor().constraintEqualToAnchor_(wcv.centerYAnchor()),
    ]
)


# set color background to white with opacity near O (barely visible)
win.setBackgroundColor_(NSColor.colorWithWhite_alpha_(0.0, 0.01))
win.setOpaque_(False)  # set background to transparent
win.setLevel_(
    NSFloatingWindowLevel
)  # set how in front it is of other windows (make it in front of other app windows and behind menu bar)


# make the window the active and put in front of the other one ( just like any other window )
win.makeKeyAndOrderFront_(None)

lyrics = ""
error_msg = None
current_track = None
last_lyric = None


def update_lyrics(timer):
    """
    Function used to refresh lyrics periodically based on the lyrics\
        Timestamp fetched from LRClib
    """
    # access the variable outside the function
    # added error_msg when no connection or faillure to access api
    global lyrics, current_track, last_lyric, error_msg
    song = get_song()

    if song is None:
        return

    key = (song[0], song[1])
    # check if its a new song
    if key != current_track:
        current_track = key
        last_lyric = None
        for box in lyrics_boxes:
            box.setLineBreakMode_(NSLineBreakByWordWrapping)
            box.setPreferredMaxLayoutWidth_(460)
            box.setStringValue_("")
        lyrics_boxes[1].setStringValue_(f"{song[0]} - {song[1]}")

        try:
            lyrics, error_msg = fetch_lyrics(song) or ""
            lyrics = lyrics or ""
        except Exception:
            lyrics = ""

    if lyrics is None:
        return

    if not lyrics:
        for lyric in lyrics_boxes:
            lyric.setStringValue_("")
        lyrics_boxes[1].setStringValue_(f"{song[0]} - {song[1]}")
        lyrics_boxes[2].setStringValue_(error_msg or "♪♪♪")
        return

    new_prev, new_curr, new_next = match_lyrics(lyrics, song[4])
    lyrics_boxes[1].setFont_(NSFont.boldSystemFontOfSize_(30))

    if not new_curr:
        new_curr = f"{song[0]} - {song[1]}"
    if new_curr != last_lyric:
        new_prev, new_curr, new_next = [
            "♪♪♪" if not lyric.strip() else lyric
            for lyric in (new_prev, new_curr, new_next)
        ]

        last_lyric = new_curr
        lyrics_boxes[0].setStringValue_(new_prev)
        lyrics_boxes[1].setStringValue_(new_curr)
        lyrics_boxes[2].setStringValue_(new_next)


# create a icon for the top menu bar 
status_item = NSStatusBar.systemStatusBar().statusItemWithLength_(
    NSVariableStatusItemLength
)

# set the "logo" for the  app (will be only a note for now)
status_item.button().setTitle_("♪")

# create a menu to quit the app 
menu = NSMenu.alloc().init()

# button inside the menu (no shortcut for now)
menu.addItemWithTitle_action_keyEquivalent_("Quit Lyrics HUD", "terminate:", "")

# add the menu to the bar
status_item.setMenu_(menu)            



timer = NSTimer.scheduledTimerWithTimeInterval_repeats_block_(0.2, True, update_lyrics)
win.makeKeyAndOrderFront_(None)
app.run()

# to stack box
# NSStackView
# NSUserInterfaceLayoutOrientationVertical
#  = NSStackView.stackViewWithViews_([prev_label, curr_label, next_label])
# .setAlignment_(NSLayoutAttributeCenterX)

