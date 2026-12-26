# thumb.jpg が無い社長日記 11本の見出し画像をまとめて作る（2026-12-26）
# 1本 5〜35分。上から順に回す。途中で止めたら、終わった行を消して流し直す。
# 使い方（リポジトリ直下で）: .\scripts\thumbs_missing_20261226.ps1

$ErrorActionPreference = 'Continue'
$t = Join-Path $PSScriptRoot 'codex_thumb.ps1'

& $t -Day 59 -Headline "YouTube登録者、|1500人。" `
  -Truth "Five years of a piano YouTube channel reaching 1,500 subscribers. Calm, modest pride; it is a daily habit, not a big achievement. Do not imply fame or a milestone celebration." `
  -Scene "An upright piano in a quiet room in soft morning light, a sheet of music on the stand, a coffee cup on a side table. No people, no screens, no logos."

& $t -Day 71 -Headline "書くことがなくても、|続ける。" `
  -Truth "A day with no idea what to write, writing anyway to keep a 30-day streak. Plain persistence, slightly tired. Do not imply inspiration or a breakthrough." `
  -Scene "A wooden desk by a window in early morning, an open notebook with a pen lying on a blank page, a smartphone face down. No people, no readable text."

& $t -Day 72 -Headline "宿の家具を、|自分たちで作った。" `
  -Truth "Friends spent an afternoon building furniture by hand for a new guesthouse: sanding, drilling, a built-in desk and a wooden lattice partition. Warm DIY mood. Do not imply a professional contractor." `
  -Scene "Tatami room under renovation in daylight, pale lumber, a cordless drill, sandpaper and screws on the floor, a half-built wooden lattice leaning on the wall. No people."

& $t -Day 73 -Headline "同期の結婚式。" `
  -Truth "Attending a university teammate's wedding; touched by the parents' speech, and noticing the venue's lighting and projector out of habit. Warm, celebratory. Do not show a couple or faces." `
  -Scene "An elegant wedding reception hall with round tables, white flowers, warm downlights on the ceiling and a soft projector glow on a wall. No people, no names or signs."

& $t -Day 77 -Headline "今日から、|4期目。" `
  -Truth "The company starts its fourth fiscal year; rereading the first diary entry about planting seeds and gathering friends. Quiet, forward-looking. Do not imply big profits or an event." `
  -Scene "Small green seedlings sprouting in a row of pots on a wooden windowsill in clear morning sunlight. No people, no text."

& $t -Day 78 -Headline "AIは先に行く。|僕はリアルで作る。" `
  -Truth "AI tools change fast and are hard to keep up with, but the author's aim stays the same: making fun places in the real world. Do not show robots or screens as the hero." `
  -Scene "A cozy small bar counter at dusk with warm pendant lights, wooden stools and a few glasses, the street outside softly blurred through the window. No people, no logos."

& $t -Day 79 -Headline "足し算より、|引き算。" `
  -Truth "Feeling overwhelmed; choosing to remove rather than add, doing one thing at a time and starting nothing new. Calm, minimal. Do not imply productivity tips." `
  -Scene "A nearly empty light wooden desk with a single cup and one closed notebook, white wall, soft diffused daylight, lots of negative space. No people."

& $t -Day 80 -Headline "途切れた。|今日からday1。" `
  -Truth "The daily diary streak broke for one day without reason; no drama, just starting again from day 1. Honest, matter-of-fact. Do not imply failure or celebration." `
  -Scene "A wall calendar page with one empty day among marked days, a pencil resting below it, morning light from the side. No people, no readable numbers or text."

& $t -Day 142 -Headline "眠い。|今日は早く寝る。" `
  -Truth "Very short entry: woke at 5:40, no running or piano, the event the day before was a big success, sleepy, going to bed early. Do not imply illness." `
  -Scene "A neatly made bed with a soft duvet and a dim warm bedside lamp at early evening, curtains half drawn. No people."

& $t -Day 143 -Headline "2日サボった。|また今日から。" `
  -Truth "Skipped the diary for two days; starting again today. Plain and short. Do not imply guilt or a dramatic comeback." `
  -Scene "Running shoes placed by a front door in cold early-morning blue light, a folded towel on the shoe rack. No people."

& $t -Day 147 -Headline "平均起床、|ぴったり5時50分。" `
  -Truth "Woke at 5:00, the earliest of the month; the monthly average wake-up time is now exactly 5:50, which only ties the goal of earlier than 5:50 - not a pass yet. Six days left in December. Do not imply success." `
  -Scene "A bedside alarm clock in dark pre-dawn winter light, a faint glow on the window, a piano visible softly in the background. No people, no readable clock digits."
