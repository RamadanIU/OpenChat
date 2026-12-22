import sys, cv2, numpy as np
c = int(sys.argv[2]); w = int(sys.argv[3]); o = []
for f in sys.argv[4:]:
    im = cv2.imread(f); h = int(w * im.shape[0] / im.shape[1]); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA); cv2.putText(im, f.split('/')[-1][:-4], (8, 24), 0, .7, (0, 0, 0), 4); cv2.putText(im, f.split('/')[-1][:-4], (8, 24), 0, .7, (255, 255, 255), 2); o.append(im)
while len(o) % c: o.append(o[-1] * 0)
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(o[i:i + c]) for i in range(0, len(o), c)]), [1, 92])
