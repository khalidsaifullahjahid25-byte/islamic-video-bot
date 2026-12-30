import os, json, subprocess, urllib.parse, requests, asyncio, edge_tts, datetime

KEY = os.environ["GEMINI_API_KEY"]
TOPICS = ["সত্যবাদিতা","ধৈর্য","পিতা-মাতার হক","নামাজের গুরুত্ব","গীবত থেকে বাঁচা","দান-সদকা","রাগ নিয়ন্ত্রণ","শুকরিয়া","আমানতদারি","প্রতিবেশীর হক","সময়ের মূল্য","অহংকার","হিংসা","ক্ষমা","তওবা","হালাল উপার্জন","কুরআন তিলাওয়াত","জিকির","দোয়ার আদব","মৃত্যুর স্মরণ","আখিরাত","জান্নাত","কবরের জীবন","সুন্দর চরিত্র","লজ্জা ও পর্দা","সুদের ক্ষতি","রোজার শিক্ষা","যাকাত","জুমার ফজিলত","তাহাজ্জুদ"]
day = datetime.date.today().toordinal()
topic = TOPICS[day % len(TOPICS)]

prompt = f"""তুমি বাংলা ইসলামিক কার্টুন সিরিজের লেখক। চরিত্র: দাদু (জ্ঞানী, মজার) আর নাতি রাফি (১০ বছর, কৌতূহলী)।
আজকের বিষয়: {topic}
২৪টা দৃশ্যের গল্প লেখো। মজার, আকর্ষণীয়, চিন্তাশীল, শিক্ষণীয়। মাঝে একটা কুরআনের আয়াত (সূরা ও আয়াত নম্বরসহ) আর একটা সহিহ হাদিস (বইয়ের নামসহ) থাকবে। বানিয়ে আয়াত-হাদিস দেবে না, শুধু খুব পরিচিতগুলো। শেষ দৃশ্যে এক লাইনের শিক্ষা।
শুধু JSON দাও, অন্য কিছু না:
{{"title":"আকর্ষণীয় শিরোনাম","scenes":[{{"speaker":"dadu","text":"কথা, ২০-৩০ শব্দ","image":"english cartoon scene description"}}]}}
speaker হবে dadu অথবা rafi। image-এ প্রতিবার লিখবে: same old Bangladeshi grandfather with white beard and cap, same 10 year old boy Rafi in blue panjabi, colorful 2D cartoon, village home"""

url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={KEY}"
r = requests.post(url, json={"contents":[{"parts":[{"text":prompt}]}]}, timeout=120)
txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
txt = txt.replace("```json","").replace("```","").strip()
data = json.loads(txt)
print("TITLE:", data["title"])
open("title.txt","w").write(data["title"])

async def speak(text, speaker, out):
    if speaker == "dadu":
        v = edge_tts.Communicate(text, "bn-BD-PradeepNeural", rate="-8%", pitch="-15Hz")
    else:
        v = edge_tts.Communicate(text, "bn-BD-NabanitaNeural", rate="+5%", pitch="+35Hz")
    await v.save(out)

parts = []
for i, s in enumerate(data["scenes"]):
    img = f"img{i}.jpg"; aud = f"aud{i}.mp3"; vid = f"part{i}.mp4"
    q = urllib.parse.quote(s["image"])
    try:
        b = requests.get(f"https://image.pollinations.ai/prompt/{q}?width=1280&height=720&seed={day*100+i}&nologo=true", timeout=90).content
        assert len(b) > 10000
    except Exception:
        b = requests.get(f"https://picsum.photos/seed/{day+i}/1280/720", timeout=60).content
    open(img,"wb").write(b)
    asyncio.run(speak(s["text"], s["speaker"], aud))
    subprocess.run(["ffmpeg","-y","-loop","1","-i",img,"-i",aud,
      "-vf","scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,zoompan=z='min(zoom+0.0008,1.12)':d=1:s=1280x720",
      "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",vid], check=True)
    parts.append(vid)
    print("scene", i+1, "done")

open("list.txt","w").write("\n".join(f"file '{p}'" for p in parts))
subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i","list.txt","-c","copy","video.mp4"], check=True)
print("VIDEO READY")
