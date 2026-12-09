import sys, os, time
sys.path.insert(0, '/home/user/OpenChat'); sys.path.insert(0, '/home/user/OpenChat/shorts/s07_open_tap')
os.environ.setdefault('GOOGLE_ENV_FILE', '/tmp/claude-0/s/578615367332/scratchpad/google.env')
import s07_open_tap as m
from shorts.common import pipeline as pl
times = [float(x) for x in sys.argv[2:]]
tl = pl.plan_fit(m.SHORT, dry=False, verbose=True)
out = sys.argv[1]
for T in times:
    t0 = time.time()
    p = pl.still(m.SHORT, T, os.path.join(out, 'T%05.2f.png' % T), scale=0.5, dry=False)
    print('still', T, p, round(time.time() - t0, 2))
