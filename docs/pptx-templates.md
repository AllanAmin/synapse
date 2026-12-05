# PPTX টেমপ্লেট: কী বদলেছে, কীভাবে যুক্ত হবে, কীভাবে ফেরত নেবেন

_লেখা: 2026-11-10। সব কাজ `feat/pptx-templates` ব্রাঞ্চে (তৈরি হয়েছে `bdren-prod` থেকে)। এখনো কিছু commit বা push করা হয়নি; `bdren-prod` অপরিবর্তিত।_

## ১. সিস্টেমটা কীভাবে কাজ করে (যুক্ত করার আগে জানা দরকার)

- **স্কিল ফাইল:** `skill/` ফোল্ডারের সব ফাইল সার্ভার **চালু হওয়ার সময়** একবার পড়া হয় (`api/server/index.js:197` → `initializeDeploymentSkills`)। Docker-এ এই ফোল্ডার `./skill:/app/skill` হিসেবে mount করা (`deploy-compose.yml:44`)।
  তাই স্কিলে কিছু বদলালে **backend restart** করতে হয়।
- `skill/pptx/` ফোল্ডারের প্রতিটা ফাইল ব্যবহারকারীর sandbox-এ `/mnt/data/skills/pptx/`-এ কপি হয়। AI কী করবে সেটা ঠিক করে `skill/pptx/SKILL.md`-এর লেখা।
- **এজেন্টের নির্দেশনা:** `config/phase-one-office-agents.yaml` ফাইলে থাকে। কিন্তু সার্ভার এই ফাইল সরাসরি পড়ে না, এটা **ডাটাবেসে** লেখা হয় এই কমান্ড দিয়ে:
  `node config/sync-office-agents.js ... --apply`
  তাই yaml বদলালে এই কমান্ড আবার চালাতে হবে, শুধু restart যথেষ্ট নয়।

## ২. এ পর্যন্ত যা করা হয়েছে (শুধু নতুন ফাইল, পুরনো কোনো ফাইল বদলানো হয়নি)

| ফাইল | কাজ |
|---|---|
| `skill/pptx/scripts/designs/index.js.txt` | ৬টা টেমপ্লেটের তালিকা, এলোমেলোভাবে টেমপ্লেট ও রঙ বাছাই |
| `skill/pptx/scripts/designs/base.js.txt` | সাধারণ সাহায্যকারী কোড: লেখার সীমা, ছবি ও আইকন প্রস্তুত |
| `skill/pptx/scripts/designs/kit.js.txt` | স্লাইডের ভেতরের অংশ: পয়েন্ট, ধাপ, চার্ট, টেবিল ইত্যাদি (৪টা টেমপ্লেট এটা ব্যবহার করে) |
| `skill/pptx/scripts/designs/sidepanel.js.txt` | Side Panel টেমপ্লেট |
| `skill/pptx/scripts/designs/storybook.js.txt` | Storybook টেমপ্লেট (Gamma-র ধরনে) |
| `skill/pptx/scripts/designs/pattern.js.txt` | Pattern টেমপ্লেট |
| `skill/pptx/scripts/designs/numbered.js.txt` | Numbered টেমপ্লেট |
| `skill/pptx/scripts/designs/grid.js.txt` | Grid টেমপ্লেট |
| `skill/pptx/scripts/designs/report.js.txt` | Report টেমপ্লেট |
| `tests/skill/pptx/test_designs.py` | টেস্ট (`skill/` ফোল্ডারের বাইরে, তাই sandbox-এ যায় না) |

**এখন এর প্রভাব:** কিছুই না। সার্ভার restart করলে এই ৯টা ফাইল (মোট প্রায় ১০৮ KB) sandbox-এ কপি হবে, কিন্তু `SKILL.md`-এ এদের কথা না থাকায় AI এগুলো ব্যবহার করবে না।

## ৩. যুক্ত করতে যা বদলানো হয়েছে (`feat/pptx-templates` ব্রাঞ্চে, commit হয়নি)

শুধু **২টা পুরনো ফাইল** বদলেছে (`git diff --stat`: ২টা ফাইল, ৫৭ লাইন যোগ, ২ লাইন বদল):

| ধাপ | ফাইল | কী বদলেছে |
|---|---|---|
| ১ | `skill/pptx/SKILL.md` | ১৪ নম্বর লাইনে "Create" সারির লেখা বদলেছে: আগে টেমপ্লেট, না মিললে বা কাজ না করলে আগের মতো সরাসরি `pptxgenjs`। "Creating with pptxgenjs — gotchas" অংশের ঠিক আগে নতুন অংশ **"Design templates"** যোগ হয়েছে: কীভাবে চালাতে হয়, ১১ ধরনের স্লাইড, লেখার সীমা, আইকন, ছবি, বাংলা ফন্ট, আর কখন আগের পদ্ধতিতে ফিরতে হবে। পুরনো কোনো নিয়ম মোছা হয়নি। |
| ২ | `config/phase-one-office-agents.yaml` (Presentation Assistant, ৩৬৬–৩৬৯ লাইন) | "a new deck is a pptxgenjs script" বদলে লেখা হয়েছে "a new deck is built from the skill's design templates (a pptxgenjs script that calls scripts/designs/index.js.txt)"। |

**২০২৬-১১-১০, লোকাল পরীক্ষার পরে আরও দুটো পরিবর্তন** (একই ২টা ফাইল আর `designs/kit.js.txt`):

| ফাইল | কী বদলেছে |
|---|---|
| `skill/pptx/SKILL.md` | নতুন নিয়ম "A new request gets a new version": পরের মেসেজে নতুন ডিজাইন চাইলে `deck_v2.pptx`, `deck_v3.pptx` নামে নতুন ফাইল, আগেরটা অক্ষত থাকবে। "Layouts vary by themselves" অংশে নতুন সাজানোগুলোর বর্ণনা। |
| `config/phase-one-office-agents.yaml` | শুধু Presentation Assistant-এ (৪০৬–৪১৭ লাইন) একই ভার্সন-নিয়ম। Document আর Spreadsheet Assistant-এ পুরনো নিয়মই আছে। |
| `skill/pptx/scripts/designs/kit.js.txt` | নতুন সাজানো: 2×2 গ্রিড, এক বড় আর দুই ছোট কার্ড, হাব, টাইমলাইন, সিঁড়ি, খোলা সংখ্যা, VS। কোড নিজেই সবচেয়ে কম ব্যবহৃত সাজানো বেছে নেয়, আর আগের স্লাইডেরটা পরপর দেয় না। যে সাজানো জায়গায় আঁটে না, সেটা বাদ যায়। |
| `skill/pptx/scripts/designs/sidepanel.js.txt`, `storybook.js.txt` | এই দুটোর ভেতরের স্লাইডও এখন `kit.js.txt` থেকে আসে, তাই ৬টা টেমপ্লেটেই লেআউট নিজে থেকে বদলায়। প্যানেল, ডিম্বাকার ছবি, কভার আর সেকশন আগের মতোই আছে। Side Panel এখন পয়েন্ট-স্লাইডেও ছবি নিতে পারে। |
| `skill/pptx/scripts/designs/base.js.txt` | আর ব্যবহার না হওয়া ছবি-মাপার কোড সরানো হয়েছে। প্রতিটা ফাইলের subject-এ টেমপ্লেট লেখা থাকে, যেমন `synapse-design:grid/olive`। |
| `designs/index.js.txt`, `kit.js.txt`, ৬টা টেমপ্লেট | নতুন `avoid` অপশন: নতুন ভার্সনে আগের ভার্সনগুলোর টেমপ্লেট বাদ যায়। নতুন সাজানো "strip" (গোল আইকনের সারি)। একই টেমপ্লেটে আবার বানালে সাজানোর ক্রম আলাদা হয়। |
| `skill/pptx/SKILL.md` | "A redesign must look different from every earlier version": আগের ফাইলগুলোর subject পড়ে `avoid`-এ দেওয়ার নির্দেশ। |
| `skill/pptx/scripts/designs/fit.js.txt` (নতুন) | টপিক অনুযায়ী টেমপ্লেট বাছাই। প্রতিটা টেমপ্লেট আর রঙকে ১০টা বিষয়ে ট্যাগ করা (প্রযুক্তি, ব্যবসা, বিজ্ঞান, স্বাস্থ্য, পরিবেশ, শিক্ষা, সংস্কৃতি, গবেষণা, সমাজ, খাবার), আর স্টাইল ৪ রকম (bold, calm, formal, playful)। টপিকের ইংরেজি ও বাংলা শব্দ থেকে বিষয় বোঝে; স্টাইল চাওয়া হলেও শুধু টপিকের সঙ্গে মানানসই টেমপ্লেট থেকেই বাছে। |
| `designs/kit.js.txt`, `skill/pptx/SKILL.md` | ৪টা নতুন স্লাইড ধরন, ৬টা টেমপ্লেটেই চলে: `agenda` (সূচিপত্র, ৩–৮টা অংশ), `flow` (তীর দেওয়া ২–৪ ধাপ আর ফলাফল), `quote` (উদ্ধৃতি), `team` (২–৬ জন; ছবি না থাকলে নামের আদ্যক্ষর)। সরু জায়গায় ফ্লো উপর-নিচে আর সূচিপত্র এক কলামে আসে। |
| `designs/kit.js.txt`, `skill/pptx/SKILL.md` | নতুন চারটা স্লাইড কখন ব্যবহার হবে তার নিয়ম। উদ্ধৃতিতে কারো নাম দিলে সূত্র (`source`) বাধ্যতামূলক, আর ওয়েবপেজ বা ডকুমেন্ট হলে স্লাইডে ছোট করে দেখায়। টিম স্লাইডে "Team Member", "Person 1"-এর মতো বানানো নাম দিলে কোড আটকে দেয়। ফ্লো-চার্টের বক্স লেখার মাপে ছোট হয় আর স্লাইডের মাঝখানে বসে। দুজনের আদ্যক্ষর এক হলে শেষ নামের আরেকটা অক্ষর যোগ হয় (যেমন MAm, MAl)। |
| `designs/finish.js.txt` (নতুন), `index.js.txt`, `kit.js.txt`, `SKILL.md` | **বাংলা:** ডেকে বাংলা থাকলে সেভের সময় বাংলা অক্ষর Nirmala UI ফন্ট পায়, ইংরেজি অক্ষর টেমপ্লেটের ফন্টেই থাকে। আদ্যক্ষরে "Md.", "মোঃ"-এর মতো উপাধি বাদ যায়। **Animation:** `animate: true` দিলে প্রতিটা স্লাইড fade হয়ে আসে, আর এক ক্লিকে কনটেন্ট দেখা দেয়; না চাইলে কিছুই বদলায় না। |
| `designs/index.js.txt`, `skill/pptx/SKILL.md` | `create`-এ নতুন `topic` আর `mood`। AI-কে বলা হয়েছে সবসময় topic দিতে, আর নতুন ভার্সনের জন্য ইউজারকে স্টাইল জিজ্ঞেস না করতে। |

কারণ: লোকাল পরীক্ষায় একই নামে ফাইল বানানোয় আগের দুটো ভার্সন মুছে গিয়েছিল। Synapse একই চ্যাটে একই নামের ফাইলের পুরনো রেকর্ডটাই আপডেট করে (`api/server/services/Files/Code/process.js:427-480`)। আর ইউজার অভিযোগ করেছিলেন, অনেক স্লাইডে একই ব্লক আসছে।

ঠিক কী বদলেছে দেখতে:
```bash
git diff bdren-prod -- skill/pptx/SKILL.md config/phase-one-office-agents.yaml
```

**যা বদলাবে না:** `api/`, `packages/`, `client/`-এর কোনো কোড, ডাটাবেসের গঠন, Docker image, অন্য কোনো এজেন্ট (Word, Excel, Image)।

## ৪. নিরাপদে চালু করার ধাপ

1. আলাদা ব্রাঞ্চে কাজ: `feat/pptx-templates` (`bdren-prod` থেকে)। সব পরিবর্তন **একটা commit-এ**, যাতে এক কমান্ডে ফেরত নেওয়া যায়।
2. লোকাল Synapse-এ পরীক্ষা: কয়েকটা প্রম্পট দিয়ে ডেক বানিয়ে দেখা।
3. প্রোডাকশনে পাঠানোর আগে একটা চিহ্ন রাখা:
   ```bash
   git tag pre-pptx-templates
   ```
4. Linux সার্ভারে:
   ```bash
   git pull
   docker compose -f deploy-compose.yml restart api
   node config/sync-office-agents.js --group=<আগে যেটা ব্যবহার করেছেন> --apply
   ```
   শেষ কমান্ডটা আগে `--apply` ছাড়া চালালে শুধু দেখায় কী বদলাবে (dry run)। `restart api`-এর সার্ভিসের নাম আপনার `deploy-compose.yml` অনুযায়ী মিলিয়ে নেবেন।

## ৫. ফেরত নেওয়ার উপায় (rollback)

**ক. দ্রুত উপায় (৫ মিনিট):** শুধু ২টা পুরনো ফাইল আগের অবস্থায় ফেরানো।
```bash
git checkout pre-pptx-templates -- skill/pptx/SKILL.md config/phase-one-office-agents.yaml
docker compose -f deploy-compose.yml restart api
node config/sync-office-agents.js --group=<আগেরটা> --apply
```
`designs/` ফোল্ডার থেকে গেলেও কোনো ক্ষতি নেই, কারণ তখন কেউ ব্যবহার করবে না।

**খ. পুরোপুরি মুছে ফেলা:**
```bash
git revert <pptx-templates commit>
docker compose -f deploy-compose.yml restart api
node config/sync-office-agents.js --group=<আগেরটা> --apply
```
অথবা হাতে: `skill/pptx/scripts/designs/` ফোল্ডার আর `tests/skill/pptx/test_designs.py` মুছে, ২টা ফাইল আগের মতো করে, তারপর একইভাবে restart ও sync।

**মনে রাখবেন:** yaml ফেরত নিয়ে `sync-office-agents.js` না চালালে ডাটাবেসে নতুন নির্দেশনাই থেকে যাবে।

## ৬. জানা ঝুঁকি

- টেমপ্লেটের জন্য sandbox-এ `pptxgenjs`, `react-icons`, `react`, `react-dom`, `sharp` লাগে। `SKILL.md` বলছে এগুলো আগে থেকেই ইনস্টল করা, কিন্তু আসল sandbox-এ ভার্সন এখনো যাচাই করা হয়নি। কোনো আইকনের নাম না পেলে একটা সাধারণ আইকন বসে যায়; কোনো প্যাকেজ না থাকলে AI-কে আগের পদ্ধতিতে ফিরে যেতে বলা হবে।
- বাংলা লেখা দিয়ে টেমপ্লেট এখনো পরীক্ষা হয়নি।
- আসল Synapse-এ (AI + sandbox) পুরো পথটা এখনো চালানো হয়নি: এই মেশিনে code sandbox-এর key নেই। নতুন নির্দেশনা অনুযায়ী হাতে লেখা স্ক্রিপ্ট দিয়ে ৬টা ডেক বানিয়ে পরীক্ষা করা হয়েছে।
- এই Windows মেশিনে `check_layout.py` লেখা বাইরে যাওয়া ধরতে পারে না (ফন্ট ফাইল নেই, তাই এর পুরনো ৪টা টেস্টও এখানে ফেল করে; ফাইলটা বদলানো হয়নি)। লেখা ঠিক আছে কি না সেটা PowerPoint-এ রেন্ডার করে দেখা হয়েছে।
