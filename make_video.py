import asyncio, json, math, subprocess, datetime
import edge_tts
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 60
VOICE = "en-US-AriaNeural"  # male: en-US-GuyNeural
FONT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"

def today_topic():
    topics = json.load(open("topics.json", encoding="utf-8"))
    pkt = datetime.datetime.utcnow() + datetime.timedelta(hours=5)
    return topics[pkt.toordinal() % len(topics)]

def wrap(d, text, font, width):
    lines, line = [], ""
    for word in text.split():
        test = (line + " " + word).strip()
        if line and d.textlength(test, font=font) > width:
            lines.append(line)
            line = word
        else:
            line = test
    return lines + [line]

def background(topic):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=(90 + y // 16, 170 + y // 30, 255))
    d.ellipse((780, 120, 960, 300), fill=(255, 215, 70))
    d.ellipse((-400, 1450, 800, 2400), fill=(90, 190, 100))
    d.ellipse((300, 1550, 1500, 2500), fill=(60, 160, 80))
    d.rounded_rectangle((70, 420, 1010, 1100), 50, fill="white")
    big = ImageFont.truetype(FONT, 90)
    small = ImageFont.truetype(FONT, 64)
    d.text((540, 540), topic["title"], font=big, fill=(230, 80, 60),
           anchor="mm")
    for i, line in enumerate(wrap(d, topic["text"], small, 840)):
        d.text((540, 710 + i * 120), line, font=small, fill=(30, 30, 60),
               anchor="mm")
    return img

def character(d, t):
    x = 540
    y = 1380 - abs(math.sin(t * 3)) * 90
    d.ellipse((x - 140, y - 140, x + 140, y + 140), fill=(255, 160, 60))
    blink = (t % 3) < 0.15
    for ex in (x - 50, x + 50):
        if blink:
            d.line((ex - 22, y - 35, ex + 22, y - 35), fill="black", width=8)
        else:
            d.ellipse((ex - 20, y - 60, ex + 20, y - 10), fill="black")
    mouth = 15 + abs(math.sin(t * 9)) * 35
    d.ellipse((x - 40, y + 30, x + 40, y + 30 + mouth), fill=(120, 30, 30))

async def main():
    topic = today_topic()
    await edge_tts.Communicate(topic["text"], VOICE, rate="-5%").save("voice.mp3")
    length = float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", "voice.mp3"])) + 1.5
    bg = background(topic)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "voice.mp3",
         "-af", "apad", "-t", str(length), "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "video.mp4"],
        stdin=subprocess.PIPE)
    for n in range(int(length * FPS)):
        frame = bg.copy()
        character(ImageDraw.Draw(frame), n / FPS)
        ff.stdin.write(frame.tobytes())
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("ffmpeg failed")

asyncio.run(main())
