import sys, cv2, numpy as np
o, n, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); ims = [cv2.resize(cv2.imread(f), (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for f in sys.argv[4:]]
while len(ims) % n: ims.append(np.zeros_like(ims[0]))
cv2.imwrite(o, np.vstack([np.hstack(ims[i:i + n]) for i in range(0, len(ims), n)]), [1, 90])
