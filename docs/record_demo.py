"""Record docs/demo.gif: run real commands in a real shell and draw what it prints.

usage: python docs/record_demo.py FONT.ttf   (needs pyte, pillow, and flake8-tmo on PATH)
"""
import fcntl, os, pathlib, pty, select, socket, struct, sys, tempfile, termios, threading, time

import pyte
from PIL import Image, ImageDraw, ImageFont

COLS, ROWS, SIZE, PAD = 104, 16, 14, 14
APP = '''\
import ftplib

ftp = ftplib.FTP()
ftp.connect("127.0.0.1", 2121)
print(ftp.getwelcome())
'''
COMMANDS = [  # what to type, and how long to show the result
    ("cat app.py", 1.0),
    ("timeout 3 python app.py || echo 'no answer, killed after 3 s'", 0.8),
    ("flake8-tmo app.py", 1.8),
    ("sed -i 's/2121/2121, timeout=1/' app.py", 0.3),
    ("python app.py 2>&1 | tail -1", 1.8),
]

# a server that accepts the connection and never answers
server = socket.create_server(("127.0.0.1", 2121))
kept = []
threading.Thread(target=lambda: [kept.append(server.accept()) for _ in iter(int, 1)], daemon=True).start()

work = pathlib.Path(tempfile.mkdtemp())
(work / "app.py").write_text(APP)
pid, terminal = pty.fork()
if pid == 0:
    os.chdir(work)
    os.environ.update(PS1="$ ", TERM="xterm", COLUMNS=str(COLS), LINES=str(ROWS))
    os.execvp("bash", ["bash", "--norc", "--noprofile", "-i"])

screen = pyte.Screen(COLS, ROWS)
stream = pyte.ByteStream(screen)
frames = []  # (seconds since the start, lines, cursor)
start = time.monotonic()


def watch(seconds, until_prompt=False):
    """Copy the terminal to the screen, and keep a frame whenever it changes."""
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        if select.select([terminal], [], [], min(left, 0.05))[0]:
            stream.feed(os.read(terminal, 65536))
            frames.append((time.monotonic() - start, list(screen.display), (screen.cursor.x, screen.cursor.y)))
        elif until_prompt and screen.display[screen.cursor.y].rstrip() == "$":
            return


fcntl.ioctl(terminal, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
os.write(terminal, b"bind 'set enable-bracketed-paste off'; clear\n")
watch(1)
frames, start = frames[-1:], time.monotonic()
frames[0] = (0.0, *frames[0][1:])
for command, pause in COMMANDS:
    for i in range(0, len(command), 3):
        os.write(terminal, command[i:i + 3].encode())
        watch(0.03)
    os.write(terminal, b"\n")
    watch(0.1)
    watch(20, until_prompt=True)
    watch(pause)
total = time.monotonic() - start

font = ImageFont.truetype(sys.argv[1], SIZE)
width, height = round(font.getlength("M")), SIZE + 5


def draw(lines, cursor):
    image = Image.new("RGB", (COLS * width + 2 * PAD, ROWS * height + 2 * PAD), "#1b1f24")
    pen = ImageDraw.Draw(image)
    for y, line in enumerate(lines):
        color = "#ffffff" if line.startswith("$ ") else "#ff9b8e" if "TMO" in line or "no answer" in line else "#c3cad3"
        for x, character in enumerate(line.rstrip()):
            pen.text((PAD + x * width, PAD + y * height), character, font=font, fill=color)
    x, y = PAD + cursor[0] * width, PAD + cursor[1] * height
    pen.rectangle((x, y, x + width - 1, y + height - 3), fill="#8b949e")
    return image.quantize(12, dither=Image.Dither.NONE)


times = [t for t, *_ in frames] + [total]
images = [draw(lines, cursor) for _, lines, cursor in frames]
durations = [max(20, round((b - a) * 1000)) for a, b in zip(times, times[1:])]
images[0].save(pathlib.Path(__file__).with_name("demo.gif"), save_all=True, append_images=images[1:],
               duration=durations, loop=0, optimize=True)
print(f"{len(images)} frames, {total:.1f} s")
print("\n".join(frames[-1][1]).rstrip())
