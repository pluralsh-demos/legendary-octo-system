import os
import json
import boto3
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
try:
    bedrock = boto3.client(service_name="bedrock-runtime", region_name=AWS_REGION)
except Exception:
    bedrock = None

STAGES = [
    {
        "id": 1, "hotel": "Flamingo Hotel", "boss": "羽毛が命のサイバー・フラミンゴ", "icon": "🦩",
        "intro": "「キーッ！私の美しいピンクの羽毛に埃をつけるんじゃないわよ！」",
        "env_pool": ["ピンクのネオン管", "羽が散るプールサイド", "滑りやすい大理石の床"],
        "item_pool": ["超高級羽毛ブラシ", "派手な丸型サングラス", "光るトロピカルストロー"]
    },
    {
        "id": 2, "hotel": "Bellagio", "boss": "噴水ダンサーAI", "icon": "⛲",
        "intro": "「美しき我が噴水ショーの邪魔をする者は、高圧水流の藻屑としてくれよう！」",
        "env_pool": ["轟音の高圧噴水ノズル", "大音量のクラシック音楽", "水浸しの配電盤"],
        "item_pool": ["巨大なバスタオル", "指揮棒", "ゴム長靴"]
    },
    {
        "id": 3, "hotel": "Luxor Hotel", "boss": "クイズ好きのスフィンクスドローン", "icon": "🏛️",
        "intro": "「止まれ！我が古代ハイテクなぞなぞに答えられぬ者に通過権なし！」",
        "env_pool": ["天空を貫く光線ビーム", "急勾配の黒曜石ピラミッド壁", "暗号レリーフ"],
        "item_pool": ["分厚いダジャレ辞典", "遮光ゴーグル", "黄金のスカラベ"]
    },
    {
        "id": 4, "hotel": "Caesars Palace", "boss": "孤独なカジノ皇帝（シーザー）", "icon": "👑",
        "intro": "「フン、また退屈な取り巻きか？…余を満足させてみせよ、退屈なら即処刑だ」",
        "env_pool": ["けたたましく鳴るスロットマシン群", "巨大な古代ローマ円柱", "レッドカーペット"],
        "item_pool": ["1000ドルカジノチップ", "即席カップラーメン", "金ピカのトガ"]
    },
    {
        "id": 5, "hotel": "The Sphere", "boss": "巨大感情LED球体 “スフィア様”", "icon": "🌐",
        "intro": "「【SYSTEM ALERT】巨大LED球体・スフィア様である。我を感動させてみせよ！」",
        "env_pool": ["120万個の超高輝度LEDディスプレイ", "極太の送電ケーブル", "大歓声の観光客"],
        "item_pool": ["大きな手鏡", "拡声器メガホン", "手描きスマイル看板"]
    }
]

class ActionRequest(BaseModel):
    stage_idx: int
    player_action: str
    boss_hp: int
    boss_friendship: int
    player_hp: int
    current_env: str
    current_item: str

@app.get("/api/stages")
def get_stages():
    return STAGES

@app.post("/api/action")
def take_action(req: ActionRequest):
    stage = STAGES[req.stage_idx]
    
    # スマート判定（Bedrock呼び出しまたはフォールバック）
    result = None
    if bedrock:
        try:
            prompt = f"""You are Game Master for Vegas RPG 'Vegas Befriend or Destroy'.
Stage: {stage['hotel']}, Boss: {stage['boss']}
Env: {req.current_env}, Item: {req.current_item}
Player action: "{req.player_action}"

Evaluate action as ATTACK (reduce boss HP) or FRIENDSHIP (increase friendship). 
Return JSON ONLY:
{{
  "narrative": "A lively 2-sentence description in Japanese of what happened.",
  "boss_hp_delta": -50,
  "boss_friendship_delta": 50,
  "player_hp_delta": 0
}}"""
            body = json.dumps({"anthropic_version": "bedrock-2023-05-31", "max_tokens": 400, "messages": [{"role": "user", "content": prompt}]})
            res = bedrock.invoke_model(modelId="anthropic.claude-3-haiku-20240307-v1:0", body=body)
            raw = json.loads(res["body"].read())["content"][0]["text"].strip()
            if "```json" in raw: raw = raw.split("```json")[1].split("```")[0].strip()
            result = json.loads(raw)
        except Exception:
            pass

    if not result:
        text = req.player_action.lower()
        if any(w in text for w in ["話", "友", "渡", "褒", "笑", "踊", "ブラシ", "ラーメン", "鏡", "サングラス"]):
            result = {"narrative": f"あなたの機転に{stage['boss']}の心が大きく動いた！打ち解け合っている！", "boss_hp_delta": 0, "boss_friendship_delta": 50, "player_hp_delta": 0}
        else:
            result = {"narrative": f"周りの環境を活かしたあなたの猛攻が{stage['boss']}に炸裂した！大ダメージ！", "boss_hp_delta": -50, "boss_friendship_delta": 0, "player_hp_delta": 0}

    return result

@app.get("/", response_class=HTMLResponse)
def index():
    return """
<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <title>Vegas Befriend or Destroy</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-gray-950 text-gray-100 min-h-screen flex flex-col items-center p-4">
  <div class="max-w-2xl w-full bg-gray-900 border border-purple-500/30 rounded-2xl p-6 shadow-2xl mt-4">
    <header class="text-center mb-6">
      <h1 class="text-3xl font-extrabold bg-gradient-to-r from-pink-500 via-purple-400 to-cyan-400 bg-clip-text text-transparent">
        🎰 VEGAS BEFRIEND OR DESTROY
      </h1>
      <p id="hotel-name" class="text-sm font-semibold text-purple-300 mt-1">Flamingo Hotel</p>
    </header>

    <div class="bg-gray-800/60 rounded-xl p-5 border border-gray-700 text-center mb-6">
      <div id="boss-icon" class="text-6xl mb-2">🦩</div>
      <h2 id="boss-name" class="text-xl font-bold text-pink-400 mb-1">羽毛が命のサイバー・フラミンゴ</h2>
      <p id="boss-intro" class="text-xs text-gray-400 italic mb-4"></p>
      <div class="space-y-3 max-w-md mx-auto text-left">
        <div>
          <div class="flex justify-between text-xs font-semibold mb-1 text-red-400"><span>敵 HP</span><span id="boss-hp-val">100 / 100</span></div>
          <div class="w-full bg-gray-700 h-3 rounded-full overflow-hidden"><div id="boss-hp-bar" class="bg-red-500 h-full transition-all duration-500" style="width: 100%"></div></div>
        </div>
        <div>
          <div class="flex justify-between text-xs font-semibold mb-1 text-emerald-400"><span>友好度</span><span id="boss-friend-val">0 / 100</span></div>
          <div class="w-full bg-gray-700 h-3 rounded-full overflow-hidden"><div id="boss-friend-bar" class="bg-emerald-400 h-full transition-all duration-500" style="width: 0%"></div></div>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-2 gap-3 mb-6">
      <div class="bg-gray-800/40 border border-gray-700 rounded-lg p-3">
        <span class="text-xs text-gray-400 block font-semibold mb-1">📍 周りの環境</span>
        <span id="current-env" class="text-sm text-cyan-300 font-medium"></span>
      </div>
      <div class="bg-gray-800/40 border border-gray-700 rounded-lg p-3">
        <span class="text-xs text-gray-400 block font-semibold mb-1">🎒 落ちているアイテム</span>
        <span id="current-item" class="text-sm text-amber-300 font-medium"></span>
      </div>
    </div>

    <div id="log-box" class="bg-black/40 border border-gray-800 rounded-lg p-4 h-32 overflow-y-auto mb-4 text-sm space-y-2 font-mono text-gray-300">
      <div>ゲームマスター: 敵が現れた！自由に行動を入力してください。</div>
    </div>

    <div class="flex gap-2">
      <input id="action-input" type="text" placeholder="例: アイテムを渡して褒める / 環境を使って奇襲する" class="flex-1 bg-gray-800 border border-purple-500/40 rounded-xl px-4 py-3 text-sm focus:outline-none">
      <button id="act-btn" onclick="sendAction()" class="bg-gradient-to-r from-pink-600 to-purple-600 text-white font-bold px-6 py-3 rounded-xl">行動！</button>
    </div>
    <div class="mt-4 flex justify-between text-xs text-gray-400 px-2">
      <span>あなたのHP: <strong id="player-hp-val" class="text-emerald-400">100</strong>/100</span>
      <span id="stage-counter" class="text-purple-400 font-bold">Stage 1 / 5</span>
    </div>
  </div>

  <script>
    let stages = [], cur = 0, hp = 100, fr = 0, php = 100, env = "", item = "";
    async function init() {
      const res = await fetch('/api/stages');
      stages = await res.json();
      load(0);
    }
    function load(idx) {
      cur = idx; hp = 100; fr = 0;
      const s = stages[idx];
      document.getElementById('hotel-name').innerText = s.hotel;
      document.getElementById('boss-icon').innerText = s.icon;
      document.getElementById('boss-name').innerText = s.boss;
      document.getElementById('boss-intro').innerText = s.intro;
      document.getElementById('stage-counter').innerText = `Stage ${idx + 1} / ${stages.length}`;
      env = s.env_pool[Math.floor(Math.random() * s.env_pool.length)];
      item = s.item_pool[Math.floor(Math.random() * s.item_pool.length)];
      document.getElementById('current-env').innerText = env;
      document.getElementById('current-item').innerText = item;
      update();
    }
    function update() {
      document.getElementById('boss-hp-val').innerText = `${Math.max(0, hp)} / 100`;
      document.getElementById('boss-hp-bar').style.width = `${Math.max(0, hp)}%`;
      document.getElementById('boss-friend-val').innerText = `${Math.min(100, fr)} / 100`;
      document.getElementById('boss-friend-bar').style.width = `${Math.min(100, fr)}%`;
      document.getElementById('player-hp-val').innerText = php;
    }
    function log(m) { const b = document.getElementById('log-box'); b.innerHTML += `<div>${m}</div>`; b.scrollTop = b.scrollHeight; }
    async function sendAction() {
      const inp = document.getElementById('action-input');
      const txt = inp.value.trim();
      if (!txt) return;
      inp.value = '';
      log(`<strong>あなた:</strong> ${txt}`);
      const btn = document.getElementById('act-btn');
      btn.disabled = true; btn.innerText = "...";
      try {
        const res = await fetch('/api/action', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({stage_idx: cur, player_action: txt, boss_hp: hp, boss_friendship: fr, player_hp: php, current_env: env, current_item: item})
        });
        const d = await res.json();
        hp += d.boss_hp_delta; fr += d.boss_friendship_delta; php += d.player_hp_delta;
        log(`🎲 ${d.narrative}`);
        update();
        if (hp <= 0 || fr >= 100) {
          const outcome = fr >= 100 ? "🤝 和解して友達になった！" : "💥 撃破した！";
          log(`🎉 <strong>${stages[cur].boss} と ${outcome}</strong>`);
          setTimeout(() => {
            if (cur + 1 < stages.length) { alert(`Stage ${cur + 1} クリア！ 次へ進みます！`); load(cur + 1); }
            else { alert("🏆 全ステージ制覇！ラスベガスの覇者となりました！"); }
          }, 800);
        }
      } catch (e) { log("通信エラー"); }
      finally { btn.disabled = false; btn.innerText = "行動！"; }
    }
    init();
  </script>
</body>
</html>
"""
