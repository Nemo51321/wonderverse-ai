"""Original deterministic scripts with aligned English and Persian captions."""
from __future__ import annotations
import hashlib

TOPICS = [
 {"id":"mirror-moon","category":"impossible_worlds","title":"The Moon That Reflected Tomorrow","hook":"Imagine a moon that shows tomorrow instead of tonight.","scenes":["A silent moon rises over a violet ocean.","Its surface reflects a city that has not been built yet.","One tiny light appears in the reflection: your window.","Would you travel there to see what happens next?"],"ending":"Somewhere, tomorrow may already be looking back.",
  "fa_hook":"تصور کن ماه به‌جای امشب، فردا را نشان بدهد.",
  "fa_scenes":["ماهی خاموش بر فراز اقیانوسی بنفش طلوع می‌کند.","سطح ماه شهری را بازتاب می‌دهد که هنوز ساخته نشده است.","نور کوچکی در تصویر ظاهر می‌شود: پنجره خانه تو.","برای دیدن اتفاق بعدی، به آنجا سفر می‌کنی؟"],
  "fa_ending":"شاید جایی، فردا همین حالا به تو نگاه می‌کند."},
 {"id":"three-doors","category":"visual_puzzles","title":"Choose the Door That Keeps You Safe","hook":"Three doors. One choice. Look carefully before you decide.","scenes":["Door one is covered in frost, but the room behind it glows.","Door two is warm, and its shadow moves the wrong way.","Door three is quiet. A clock above it has no hands.","Which clue would you trust: temperature, shadow, or silence?"],"ending":"The safest clue is often the one you almost ignore.",
  "fa_hook":"سه در، یک انتخاب. قبل از تصمیم خوب نگاه کن.",
  "fa_scenes":["در اول پوشیده از یخ است، اما اتاق پشت آن می‌درخشد.","در دوم گرم است و سایه‌اش در جهت اشتباه حرکت می‌کند.","در سوم ساکت است. ساعت بالای آن عقربه ندارد.","به کدام نشانه اعتماد می‌کنی: دما، سایه یا سکوت؟"],
  "fa_ending":"امن‌ترین سرنخ، اغلب همان است که نزدیک بود نادیده بگیری."},
 {"id":"tiny-ocean","category":"miniature_entertainment","title":"A Whole Ocean Inside a Teacup","hook":"What if an entire world could fit inside one teacup?","scenes":["A blue drop ripples inside a porcelain cup.","Tiny islands rise as the water turns into a miniature sea.","A little lighthouse begins to shine between the waves.","A paper boat sails toward a horizon no bigger than a spoon."],"ending":"A small world can still hold an endless adventure.",
  "fa_hook":"اگر یک جهان کامل درون یک فنجان جا می‌شد چه؟",
  "fa_scenes":["قطره‌ای آبی درون فنجانی چینی موج برمی‌دارد.","با تبدیل آب به دریایی کوچک، جزیره‌های ریز سر برمی‌آورند.","فانوس دریایی کوچکی میان موج‌ها روشن می‌شود.","قایقی کاغذی به‌سوی افقی کوچک‌تر از یک قاشق می‌رود."],
  "fa_ending":"یک دنیای کوچک هم می‌تواند ماجرایی بی‌پایان داشته باشد."},
 {"id":"perfect-loop","category":"satisfying_animations","title":"The Impossible Perfect Loop","hook":"Watch closely: can you spot where this loop begins?","scenes":["A glass sphere rolls down a smooth spiral.","It becomes a glowing ring and passes through itself.","The ring turns into the spiral that started the motion.","The final frame matches the first frame exactly."],"ending":"If you blinked, the beginning disappeared.",
  "fa_hook":"با دقت نگاه کن: می‌توانی نقطه شروع این چرخه را پیدا کنی؟",
  "fa_scenes":["گوی شیشه‌ای روی مسیری مارپیچ و صاف می‌غلتد.","گوی به حلقه‌ای درخشان تبدیل می‌شود و از درون خودش می‌گذرد.","حلقه دوباره به همان مارپیچی تبدیل می‌شود که حرکت را آغاز کرد.","قاب آخر دقیقاً با قاب اول یکسان است."],
  "fa_ending":"اگر پلک زده باشی، نقطه شروع ناپدید شده است."},
 {"id":"last-message","category":"twist_stories","title":"The Last Message From Earth","hook":"An astronaut receives one final message from Earth.","scenes":["The signal arrives after twelve years of silence.","It contains only four words: do not come home.","A second signal follows, timestamped tomorrow.","The astronaut looks out and sees Earth sending the message."],"ending":"The mystery is not who sent it. It is when.",
  "fa_hook":"فضانوردی آخرین پیام را از زمین دریافت می‌کند.",
  "fa_scenes":["سیگنال پس از دوازده سال سکوت از راه می‌رسد.","پیام فقط چهار کلمه دارد: به خانه برنگرد.","سیگنال دومی می‌رسد که تاریخش برای فرداست.","فضانورد به بیرون نگاه می‌کند و می‌بیند زمین پیام را می‌فرستد."],
  "fa_ending":"معما این نیست که چه کسی پیام را فرستاده؛ مسئله زمان ارسال آن است."},
]
def choose_topic(seed=""):
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    return TOPICS[int.from_bytes(digest[:4], "big") % len(TOPICS)]
def build_script(topic, video_format="shorts"):
    lines = [topic["hook"], *topic["scenes"], topic["ending"]]
    fa_lines = [topic["fa_hook"], *topic["fa_scenes"], topic["fa_ending"]]
    if video_format == "long":
        lines = [topic["hook"], *topic["scenes"], "Pause and decide what you would do.", *topic["scenes"], topic["ending"]]
        fa_lines = [topic["fa_hook"], *topic["fa_scenes"], "کمی مکث کن و تصمیم بگیر که چه‌کار می‌کنی.", *topic["fa_scenes"], topic["fa_ending"]]
    if len(lines) != len(fa_lines):
        raise ValueError("English and Persian subtitle lines must align.")
    return {"title": topic["title"], "topic_id": topic["id"], "format": video_format,
            "narration": " ".join(lines), "scenes": lines, "fa_scenes": fa_lines}
