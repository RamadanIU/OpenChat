# Общая библиотека серии бумажных шортсов

Один набор кода для 8 вертикальных мультиков (9:16, 1080x1920, 30 fps, 30–40 с, с озвучкой), которые должны выглядеть как ОДНА серия
с одними и теми же героями. Всё лежит в `/home/user/OpenChat/shorts/common/`. Читайте этот файл и код; визуальные правила - в
[`style_bible.md`](style_bible.md). Образцы: `demo/cast_sheet.png` (герои), `demo/poses_sheet.png` (27 поз), `demo/sets_sheet.png`
(комната, двор, настроения, реквизит), `demo/demo.mp4` (готовый ролик ~11.6 с на этой библиотеке).

## 0. Жёсткие правила (нарушать нельзя)

1. **Лица гладкие у всех** (люди и кот): нет глаз, носа, рта, бровей, ресниц, зрачков. У кота только уши и усы. Эмоции - поза, жест,
   наклон головы, хвост и уши кота, значки над головой (`chars.icon`), цвет фона. В коде нет и не должно быть функций/имён для черт
   лица: `python3 shorts/common/lint_faces.py` (AST-проверка имён) обязан проходить для ваших файлов тоже.
2. **Музыки нет вообще**: ни фона, ни песен, ни напева, ни инструментов, ни тональных «звоночков». Звук = голос + естественные
   нетональные шумы (`sfx.py`). Единственные тоны - короткие «мяу» кота (0.3–0.6 с). Проверка: `check_audio_no_music.py`.
3. Женщины - в закрытой одежде и платке (Марьям: платок закрывает волосы целиком, платье до пола; Мама в кадре - только рука в
   длинном рукаве: `chars.mom_hand`). **Пророков, ангелов, Аллаха не рисуем. Арабской письменности и аятов в кадре нет.**
4. Без стробов и резких вспышек: спокойная динамика. Нижние 15% кадра (y > 1632) спокойные, действие между y 430 и 1560.
5. Герои - дословно как в сценарии (одежда и цвета заданы в `chars.py`, не меняйте).
6. Ключ API нигде не печатаем, не пишем в файлы и логи. Git не трогаем.

**Честная заметка про «мягкий звон».** В сценариях стоит «мягкий звон» (озарение, дедушкина мысль). Настоящий звон - это тон, а тонов у
нас нет. Он заменён на **`shimmer`** (длинный, ~1.1 с, воздушный шелест с искорками-щелчками из фильтрованного шума) и **`pshik`**
(короткий «пшик»). Это нетональный звук-«озарение». Так же «звон посуды/чашек/ложки» = короткие шумовые щелчки `clink`, `cups`, `spoon`
(без звенящего тона), «звон осколков» = `shard`. «Копилка-свинка» заменена на **глиняную копилку-кувшинчик** (`jar`): животных с
рисованной мордой у нас нет.

## 1. Быстрый старт

```bash
cd /home/user/OpenChat
cp shorts/common/template_short.py shorts/s01_name/s01_name.py      # и правьте биты
export GOOGLE_ENV_FILE=/путь/к/google.env                          # файл со строками `export GOOGLE_API_KEY=...` (ключ не печатается)
python3 shorts/s01_name/s01_name.py --dry --still 3.0              # один кадр (PNG) без озвучки, секунды: tilt-shift+зерно как в видео
python3 shorts/s01_name/s01_name.py --preview --dry                # черновик 540x960 @15 fps, без TTS
python3 shorts/s01_name/s01_name.py --preview                      # черновик с настоящим голосом
python3 shorts/s01_name/s01_name.py                                # финал: озвучка -> кадры -> mp4 -> verify -> контрольный лист
```

Импорт в скрипте шортса:

```python
import sys; sys.path.insert(0, '/home/user/OpenChat')
from shorts.common import pipeline as pl, chars, sets, paper as pp, sfx
```

Минимальный шортс (полный образец - `template_short.py` и `demo/demo_short.py`):

```python
def hook(c):                                     # c = pl.Ctx; рисует ОДИН кадр как функцию времени c.t
    c.back(sets.ROOM)                            # задние слои комнаты
    with c.world():                              # плоскость героев (камера применена)
        chars.YUSUF.draw(c.cv, 540, 1500, 1.0, chars.idle(c.t), c.t)
    c.front(sets.ROOM)                           # размытый передний план по нижнему краю

SHORT = pl.Short('s01_name', 'Родителям: учим делиться',
                 [pl.Beat('hook', hook, window=2.0, lines=[pl.Line('narrator', 'Юсуф нашёл финик.')],
                          sfx=[(0.25, 'pshik', 0.8)])])
if __name__ == '__main__':
    pl.main(SHORT)
```

## 2. Конвенции

- **Координаты**: «мир = холст» 1080x1920, начало слева-сверху, y вниз, единицы - логические пиксели. Весь код рисует в этих
  координатах; превью (540x960) масштабируется автоматически. Углы в градусах.
- **Время**: секунды. В `draw(ctx)` есть `c.t` (от начала бита), `c.T` (от начала ролика), `c.u` (0..1 по биту), `c.dur`. Кадр - чистая
  функция времени, состояния между кадрами нет (рендер идёт параллельно кусками).
- **Масштаб героев** (scale=1): Юсуф ~440 px (до макушки), Марьям ~370, Хасан ~700 (с чалмой), Сосед ~555, друзья ~410, Финик сидя ~250 px (с ушами). Точка `(x, y_ground)` -
  касание земли между ног (сидя - поверхность сиденья).
- **Линия ног**: комната `sets.Room.FLOOR_Y=1480` (диапазон 1290..1620), двор `sets.Yard.FLOOR_Y=1440` (1280..1640).
  Сиденье дивана `Room.SOFA_SEAT_Y=1150`, ступенька двора `Yard.STEP_SEAT_Y=1262` - сидящий герой ставится туда.
- **Безопасные зоны** (константы `pl.SAFE_TOP=430`, `pl.SAFE_BOTTOM=1560`, `pl.PLAQUE_Y0/Y1=190/420`): действие и герои - y 430..1560;
  плашка родителям - y 190..420; нижние ~15% (y > 1632) спокойные: размытые карточки переднего плана, без важного.
- **Камера**: `sets.Camera(cx, cy, zoom, rot, shake)`; ключи в `Beat.cam=[(t, Camera), ...]` (плавно, ease) или функция `t -> Camera`.
  Слои фона двигаются с параллаксом (стена 0.55, середина 0.7, герои 1.0, передний план 1.35). Смена кадра или движение камеры
  каждые 2–3 с, хук - в первые 2 с (verify предупредит о «мёртвых» отрезках дольше 3 с).
- **Ритм**: `pp.spring/damped/ease_*`; pop-up на шарнире: `with pp.popup(cv, x, y_base, t, t0): ...`.

## 3. Таймлайн по реальным WAV

`Beat.dur = max(window, lead + Σ(голос + gap) + pause)`. Реплики озвучиваются до рендера, берутся реальные длительности WAV; следующие биты
сдвигаются. Итог должен быть **30–40 с** (иначе pipeline печатает предупреждение; если больше 40, паузы автоматически сжимаются до 30%;
если и этого мало - добавьте `Line.style='a bit faster'` или сократите текст). `Beat.line_t[i]/line_end[i]` - начало/конец реплики от начала бита
(доступны в `sfx=lambda b: [...]` и в `draw` через `c.since(i)`, `c.line_active(i)`). Герой «говорит» телом: `c.talk('yusuf')` -
громкость его голоса 0..1 в этот момент; подмешайте в `bob`, `head_tilt` и т.п.

Стандартная концовка добавляется сама (4 с, идентичная у всех роликов): Юсуф машет рукой, Финик лапой, плашка
«Полная серия — в Telegram, ссылка в профиле», рассказчик: «Полную историю смотрите в нашем Telegram-канале.». Не переопределяйте.

**Плашка родителям** (`Short(name, plaque, ...)`): 1–2 строки (до ~60 знаков), шрифт 64–76 px (авто-перенос и уменьшение до 56), бумажная
карточка, y 190..420, на весь ролик (въезжает сверху с пружинкой, рисуется ПОСЛЕ tilt-shift - всегда резкая).

## 4. Озвучка (tts_service.py)

```python
from shorts.common import tts_service as tts
wav = tts.say('yusuf', 'Смотри, какой большой!')                  # путь к WAV 24 кГц mono (кэш или новый запрос)
wav = tts.say('hasan', 'Сядь.', style_extra='softer, slower')
```

`pipeline` сам вызывает `say` для каждой `Line`. Что делает сервис:

- **Единая очередь на все процессы**: `fcntl`-блокировка + метки времени в `.cache/tts/_rate.json`; не больше 3 запросов в минуту на
  пару (модель, ключ), окно 64 с (запас). Пары: модели `gemini-3.8-flash-tts` (Interactions API, `annotations.speech_metadata.style`,
  `response_format audio/wav`) -> `gemini-3.8-flash-lite-tts` -> `gemini-3.1-flash-tts-preview` -> `gemini-2.5-flash-preview-tts`
  (`generateContent`), по два ключа (основной и запасной). Лучшую модель ждём до 35 с, иначе уходим на следующую.
- **Кэш**: `.cache/tts/<персонаж>_<hash(текст+голос+стиль)>.wav`; тот же текст не озвучивается дважды (поэтому концовка идентична).
- 429: разбираем «retry in Ns», пара блокируется, идём на следующую; «per day» -> блок на час. 401/403: пара блокируется, пробуем другой ключ.
  400: модель блокируется на 10 мин. Попыток на реплику не больше 8. Ключ идёт только в заголовок `x-goog-api-key`.
- Обработка WAV: срез тишины по краям (оставляем 100 мс), нормализация громкости (RMS речи -20 dBFS, пик ≤ -1.5 dBFS). Без ресэмплинга и сжатия.
- **Каст** (один словарь `tts_service.CAST`, больше нигде голоса не задаются): `narrator` Algieba (рассказчик), `yusuf` Puck, `maryam` Achernar,
  `hasan` Charon, `neighbor` Orus, `friend1/2/3` Fenrir/Zephyr/Umbriel (за кадром), `mom` Sulafat (за кадром). Стили на английском; в каждом
  есть «Spoken prose only: never sing, hum or chant; no musical intonation.» `python3 shorts/common/tts_service.py cast`.
- **Пакетно заранее** (лог без ключа): `python3 shorts/common/tts_service.py batch lines.json [--out DIR]`,
  `lines.json = [{"id": "b01", "char": "yusuf", "text": "..."}]` -> `DIR/<id>.wav` и `manifest.json` с длительностями.
  `python3 shorts/common/tts_service.py status` - состояние лимитов.
- **Квота**: на всю серию (8 роликов по ~10–14 реплик, не считая концовку, которая озвучена один раз) нужно ~100 реплик; при ~6 запросах/мин
  на две ключа это ~20 минут чистого времени очереди, если дневная квота позволяет. Тембр Yusuf/Maryam получен стилем промпта
  (голоса взрослые, звучат по-детски благодаря стилю) - проверяйте на слух.
- **РЕЗЕРВ при исчерпании дневной квоты**: `tts_service.py batch lines.json --onevoice` (или `tts.say_onevoice('yusuf', [тексты])`): все реплики ОДНОГО голоса
  одним запросом, с длинными паузами, затем нарезка по тишине (поиск пауз по энергии, как silencedetect); результаты кладутся в тот же кэш,
  так что `pipeline` потом найдёт их. Запросов на шорт = числу голосов (3–5). Минус: чуть менее управляемая интонация; всегда проверяйте нарезку на слух.

## 5. Звук (sfx.py)

Процедурные звуки 24 кГц из шума и огибающих. `sfx.names()` - все имена; `sfx.render(name, seed)` - массив; события в `Beat.sfx`:
`(t, name[, gain[, kwargs]])`, t от начала бита (`sfx=lambda b: [...]` - если нужно привязать к `b.line_t/line_end`).
Шаги в такт ногам: `[(t, 'step_carpet') for t in chars.footfalls(x0, x1, t0, t1, step_len)]`; длина шага ~70–85 px совпадает с `chars.step_phase`.

| Из сценария | Звук (`name`) |
|---|---|
| шаги: ковёр / камень / песок / дерево | `step_carpet`, `step_stone` (= `step`), `step_sand`, `step_wood`; прыжок: `hop` |
| шорох бумаги, пакетов, ткани | `rustle_paper` (`rustle`), `rustle_bags`, `rustle_cloth` (`swish`) |
| глухой удар, шлёпок по лбу, хлопок, стук, кубики | `thump`, `slap`, `clap`, `knock`, `cubes`, `ball_bounce`, `sack_drop` |
| «мягкий звон» (озарение, дедушка, обещание) | **`shimmer`** (воздушный шелест, ~1.1 с) или **`pshik`** (короткий) - НЕ тон |
| звон посуды, чашек, ложки | `clink` (`dish`), `cups`, `spoon` (шумовые щелчки) |
| свист мяча, осколки (ваза) | `whistle_ball`, `shard` |
| чавканье, нож по доске | `chew`, `knife_board` |
| вода: плеск, струя, капля, скрип крана | `splash`, `water_stream` (`dur=`), `drop`, `squeak` |
| дождь, ветер (негромко, не перебивая голос) | `rain`, `wind` |
| кот | `meow`, `meow_short`, `meow_scared`, `meow_grumpy`; мурчание `purr` (`dur=`) |
| вздох, шмыганье | `exhale` (`sigh`), `sniff` |

`sfx.mix_track(duration, voice_events, sfx_events, out=None)`: голос громче sfx, под голосом sfx притушены, loudnorm I=-18 LUFS (2 прохода) при записи в `out`.
`pipeline` вызывает его сам; демо дало -17.9 LUFS, true peak -2.1 dBFS. Ролик сводится в AAC 192k стерео 48 кГц.

## 6. Рисование: API (кратко; докстринги в коде подробные)

### `paper.py` - бумага
- Лист: `pp.sheet(cv, path, color, seed, lift=6, ...)` (тень -> срез -> тело с волокном -> блик -> линия реза), накладка `pp.part(cv, path, color, seed, lift=2.2)`,
  чернила/строчки `pp.ink(cv, points_or_path, w, color, a, dash=(on,off))`, кривая `pp.smooth_curve(points)`.
- Формы (с «ручной» волнистостью): `pp.rrect(x,y,w,h,r)`, `pp.ellipse(cx,cy,rx,ry)`, `pp.blob`, `pp.scallop`, `pp.poly(points, r)`, `pp.ngon`, `pp.capsule(x1,y1,x2,y2,r1,r2)`,
  `pp.ribbon(points, widths)`, `pp.cloud`, `pp.union`, `pp.outline(points)`; `seed` - разный разброс тона и контура у каждого листа.
- Запекание: `pp.bake(key, draw_fn, bbox, ...)` -> `Sprite`; `sprite.draw(cv, x, y, rot, sx, sy, alpha, shadow)`. Всё статичное рисуйте через bake (в 5–15 раз быстрее).
- Текст/плашки: `pp.draw_text`, `pp.fit_lines(text, max_w, sizes, max_lines)`, `pp.label_card(cv, lines, cx, cy, size)` (шрифт Comfortaa с кириллицей).
- Анимация: `pp.spring/damped/ease_in_out/ease_out_back/pingpong/noise1`, `pp.popup`, `pp.keys(t, [(t, v), ...])`.
- Цвета: `pp.PAL` (имена: cream, ink, sand, olive, terra, sky, caramel, kamis, pink, peach, beige, vest, ginger, anger, calm, heavy, glow ...), `pp.mix/shade/tint`.
  Тени всегда цветные (тёплые, как цвет мира), не серые и не чёрные.

### `chars.py` - герои (марионетки из бумажных деталей)
`chars.YUSUF, MARYAM, HASAN, NEIGHBOR, FRIENDS[0..2], CAT`.
`rig.draw(cv, x, y_ground, scale, pose, t, floor_shadow=True)` возвращает якоря; `rig.anchor('head_top'|'head'|'chest'|'hip'|'hand_a'|'hand_b'|'feet'|'head_side', x, y, scale, pose, t)`.
`Pose(...)`: `facing ±1`, `lean`, `bob`, `sy/sx`, `head_tilt`, `head_pitch`, `head_turn`, `arm_a/arm_b=(плечо, локоть)` (плечо 0 - вниз, 90 - в сторону, 180 - вверх), `leg_a/leg_b`,
`crouch`, `sit`, `shoulders`, `item_a/item_b` (имя реквизита), `breath`; `pose.with_(...)`.
Пресеты поз: `idle walk run sit_cross crouch arms_up arms_behind_back hand_to_forehead point hold_out clap wave shrug cross_arms head_down hands_folded hands_on_head
shoulders_drop jump scared_hop fists hand_on_chest spread_arms raise_finger chin_in_hands hand_on_shoulder palms_on_table`; разворот `chars.turn(f0, f1, k)`;
ключи `chars.pose_keys(t, [(t, pose), ...])`. Ходьба: `chars.walk(chars.step_phase(пройденный_путь, 85))` - ноги не скользят.
Кот: `chars.CAT.draw(cv, x, y, scale, chars.cat_sit(t) | cat_walk(phase) | cat_tail_wag | cat_ears_back | cat_paw_reach | cat_jump | cat_arch | cat_lie | cat_rub | cat_look | cat_eat | cat_paw_on_head, t)`;
эмоции - хвост, уши, шерсть дыбом (`cat_arch`). Значки: `chars.icon(cv, 'sweat'|'question'|'exclaim'|'bulb'|'sparks'|'steam', x, y, t, t0, t1)` над `anchor('head_top')`.
Рука Мамы: `chars.mom_hand(cv, x_запястья, y, rot, scale, kind='open'|'fist'|'point', t, item='spoon')` - рукав уходит за край кадра.

### `sets.py` - набор и реквизит
- `sets.ROOM`: `c.back(ROOM, mood, amount)`, `c.front(ROOM)`, `ROOM.table(cv, x, y_ground, scale, items)`; окно, диван с подушками, ковёр, полка.
  `sets.YARD`: небо, облака, стена с воротами, пальма, дорожка, ступенька; `c.back(YARD, friends=True)` - друзья за воротами (подпрыгивают, машут; голоса за кадром).
- Настроение фона: `mood` = `'anger'` (красный), `'calm'` (голубой), `'heavy'` (тёмный), `'warm'`; `amount` 0..1 (плавно меняйте во времени).
- Реквизит: `sets.draw_prop(cv, 'plate:5', x, y, rot, scale)` и в руку героя `Pose.item_a='plate:5'`. Имена: `bag[:цвет] bags ball beads bowl[:цвет] bread catbowl cube[:цвет] cup[:цвет] date date_half finger
  finger_up jar pot rag saucer shard[:i] soup spoon stone tray teapot vase plate[:n_fиников]`.
- Готовые сборки: `sets.cube_tower`, `sets.cube_scatter`, `sets.water_stream`, `sets.puddle`, `sets.sink(cv, x, y_base, t, flow)` (кран с раковиной; кот сидит на раковине).
- Свои фоны: `sets.Layer(key, draw_fn, depth, bbox=..., opaque=...)` - запечённый слой с параллаксом.
- Камера: `sets.Camera`, `sets.cam_keys`. Пост-эффекты (tilt-shift, виньетка, зерно) накладывает pipeline сам.

### `pipeline.py` - сборка
`pl.Short(name, plaque, beats, out_dir=None, fps=30, expect_len=(30,40))`, `pl.Beat(name, draw, window, lines, lead=0.3, pause=0.5, sfx, cam, trans='cut'|'slide'|'up'|'fade'|'hole', trans_dur=0.45, tilt=True)`,
`pl.Line(char, text, style='', gap=-1)`, `pl.Ctx` (`cv, t, T, u, dur, cam, world(), back(), front(), sharp(fn), talk(char), since(i), line_active(i)`).
`c.sharp(fn)` - рисовать ПОСЛЕ tilt-shift (подписи, значки, всё, что должно остаться резким). Переходы - бумажные листы (сползающий лист с тенью, круглая дырка, фейд).
Служебное: `pl.plan_fit`, `pl.render_video`, `pl.build_audio`, `pl.mux`, `pl.verify(mp4)`, `pl.contact_sheet(mp4, times)`, `pl.stillness(mp4)`, `pl.still(short, T, path)`, `pl.bench(short)`.

## 7. Сборка видео

`pl.main(SHORT)` (или `pl.build(SHORT)`) делает: (1) озвучка и таймлайн; (2) звуковая дорожка (`work/track.wav`); (3) **прогрев кэша спрайтов в родителе**,
затем `multiprocessing.Pool(2)` (fork): каждый процесс рисует куски по 2 с и пишет кадры RGBA по каналу в `ffmpeg` (libx264 `-g 30`, crf 19, yuv420p), зерно бумаги и
виньетка накладываются в ffmpeg фильтром `blend=multiply` в `gbrp`; (4) куски склеиваются **без перекодирования** (`concat -c copy`); (5) микс звука `aac 192k`, `+faststart`;
(6) `verify` и контрольный лист. Результат: `<out_dir>/<name>.mp4`, `<name>_sheet.png`, рабочее - `<out_dir>/work/`. Процесс сам делает `nice -n 10`; не больше 2 процессов рендера на скрипт.
Параллельно запускать несколько СВОИХ сборок не нужно: машина общая (4 ядра, 15 ГБ на 8 агентов).

**Режим `--preview`**: 540x960 @15 fps (в ~3 раза быстрее), для просмотра ритма и кадров. Финальный файл - только без `--preview`.

**Контрольный лист**: `pl.contact_sheet('/путь/video.mp4', [0.4, 2, 4, ...])` -> PNG рядом с видео (кадры в моменты `times`, с подписями).
Смотрите его глазами перед сдачей: читаются ли герои, нет ли наложений, не уехало ли действие за безопасную зону.

**`pl.verify(mp4)`** проверяет: ffprobe (длительность 30–40 с, число кадров, **1080x1920**, yuv420p, aac), `lint_faces`, `check_audio_no_music`, «мёртвые» отрезки без движения ≥ 3 с.
Печатает ИТОГ OK или список проблем; код возврата CLI 0/1. Запустить вручную: `python3 -c "from shorts.common import pipeline as pl; pl.verify('x.mp4')"`,
`python3 shorts/common/check_audio_no_music.py x.mp4`, `python3 shorts/common/lint_faces.py shorts/s01_name`.

## 8. Время кадра (замер)

Машина: 4 ядра общие на 8 агентов, всё под `nice -n 10`; цифры - при относительно свободной машине, на загруженной будет медленнее.

| Сцена | Рисование на процесс | Стена при Pool(2) |
|---|---|---|
| `demo/demo_short.py`: комната, 2–3 героя, плашка, tilt-shift, переходы, концовка; 348 кадров 1080x1920 | ~0.15 с/кадр | **0.082 с/кадр** (28.4 с рендера + 7.6 с прогрева; с прогревом 0.103) |
| `demo/heavy_scene.py` (худший случай: двор с пальмой и друзьями, 5 героев + кот, переходы), `--bench 60` | ~0.17 с/кадр | **0.113 с/кадр** |

Цель ≤ 0.25 с/кадр при Pool(2) выполнена с запасом (в 2–3 раза). Ролик 36 с = 1080 кадров ≈ 2–3 минуты рендера + прогрев ~10 с. Состав кадра на процесс: набор ≈ 8–60 мс
(двор с пальмой дороже комнаты), 3–4 героя ≈ 15–40 мс, tilt-shift ≈ 25–35 мс, запись в ffmpeg ≈ 10 мс. Что тормозит: не запечённые (прямо рисуемые) листы - ~3–5 мс каждый, крупные
полупрозрачные слои с поворотом (~12 нс/пиксель); что помогает: `pp.bake`, `sets.Layer`, мелкие `bbox`. Замер своего ролика: `python3 s01.py --bench 40`.

## 9. Что есть, чего нет (риски)

- **Квота TTS** - главный риск (см. раздел 4): ≤3 запросов/мин на пару, дневная квота неизвестна. Итерируйте картинку с `--dry`/`--still`, озвучивайте один раз; не меняйте текст/стиль
  без необходимости (кэш по хэшу). Если дневная квота кончилась - `--onevoice`.
- Тембр детей - из стиля, а не из детских голосов: слушайте результат. Отдельных запасных голосов в проверке нет; замена голоса - строка в `CAST`.
- Из-за гладких лиц «говорящий» читается только по кивку/подъёму тела и значку; используйте `c.talk(char)` и реплики на фоне крупного плана.
- Нет ни одного живого животного кроме кота; нет людей кроме перечисленных. Новых героев не добавляйте без согласования (должны быть те же).
- Тон и контур каждого листа бумаги задаются `seed`; не меняйте seed в `chars.py`/`sets.py`, иначе у героев «поплывёт» оттенок деталей относительно других роликов серии.
