"""Flow graph of accept_invite (members.py lines 57-112), drawn the way the RIPT lecture does (6.2.3):
numbered circles, decision nodes shaded, edges marked T/F, the compound while condition split in two."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

DECISIONS = {1, 3, 4, 6, 8, 10, 12, 14}
POS = {
    1: (0, 16), 2: (2.2, 16), 3: (0, 14.5), 4: (0, 13), 5: (-1.8, 13.75), 6: (0, 11.5), 7: (2.2, 11.5),
    8: (0, 10), 9: (-1.8, 9.25), 10: (0, 8.5), 11: (2.2, 8.5), 12: (0, 7), 13: (2.2, 7),
    14: (0, 5.5), 15: (2.2, 5.5), 16: (0, 4), 17: (0, 2.5),
}
# (from, to, label, curve)
EDGES = [
    (1, 2, "T", 0), (1, 3, "F", 0), (3, 4, "T", 0), (3, 6, "F", -0.55), (4, 5, "T", 0), (4, 6, "F", 0),
    (5, 3, "", 0), (6, 7, "T", 0), (6, 8, "F", 0), (8, 9, "T", 0), (8, 10, "F", 0), (9, 10, "", 0),
    (10, 11, "T", 0), (10, 12, "F", 0), (12, 13, "T", 0), (12, 14, "F", 0), (14, 15, "T", 0),
    (14, 16, "F", 0), (16, 17, "", 0),
    (2, 17, "", 0), (7, 17, "", 0), (11, 17, "", 0), (13, 17, "", 0), (15, 17, "", 0),
]
N, E, P = len(POS), len(EDGES), len(DECISIONS)
assert E - N + 2 == P + 1 == 9, (E, N, P)

R = 0.36
fig, ax = plt.subplots(figsize=(5.6, 8.4))
ax.set_xlim(-2.8, 3.9)
ax.set_ylim(1.4, 16.8)
ax.set_aspect("equal")
ax.axis("off")
BUS = 3.25
exits = (2, 7, 11, 13, 15)


def rim(a, b):
    (xa, ya), (xb, yb) = POS[a], POS[b]
    d = ((xb - xa) ** 2 + (yb - ya) ** 2) ** 0.5
    ux, uy = (xb - xa) / d, (yb - ya) / d
    return (xa + ux * R, ya + uy * R), (xb - ux * R, yb - uy * R)


arrow = dict(arrowstyle="-|>", lw=0.9, color="#222", shrinkA=0, shrinkB=0)
for a, b, label, curve in EDGES:
    if b == 17 and a in exits:
        continue
    p, q = rim(a, b)
    ax.annotate("", xy=q, xytext=p, arrowprops={**arrow, "connectionstyle": f"arc3,rad={curve}"})
    if label:
        (xa, ya), (xb, yb) = POS[a], POS[b]
        if curve:
            lx, ly = xa + 0.75, (ya + yb) / 2 + 0.6
        elif abs(ya - yb) < 1e-6:  # sideways
            lx, ly = (p[0] + q[0]) / 2, ya + 0.22
        elif abs(xa - xb) < 1e-6:  # down
            lx, ly = xa - 0.28, (p[1] + q[1]) / 2
        else:
            lx, ly = (p[0] + q[0]) / 2 + 0.05, (p[1] + q[1]) / 2 + 0.25
        ax.text(lx, ly, label, ha="center", va="center", fontsize=9, fontweight="bold", color="#b00020")
# exits share one line down to node 17
ax.plot([BUS, BUS], [POS[2][1], POS[17][1]], color="#222", lw=0.9)
for k in exits:
    ax.plot([POS[k][0] + R, BUS], [POS[k][1]] * 2, color="#222", lw=0.9)
ax.annotate("", xy=(POS[17][0] + R, POS[17][1]), xytext=(BUS, POS[17][1]), arrowprops=arrow)

for n, (x, y) in POS.items():
    face = "#f4a259" if n in DECISIONS else "#ffffff"
    ax.add_patch(plt.Circle((x, y), R, fc=face, ec="#222", lw=1.0, zorder=3))
    ax.text(x, y, str(n), ha="center", va="center", fontsize=10, zorder=4)

ax.text(-2.75, 1.55, f"N = {N} nút, E = {E} cung, P = {P} nút quyết định (tô màu)\n"
        f"V(G) = E - N + 2 = {E} - {N} + 2 = {E - N + 2};  V(G) = P + 1 = {P + 1}", fontsize=8.5, va="bottom")
fig.savefig("cfg-accept-invite.png", dpi=220, bbox_inches="tight")
print("V(G)", E - N + 2)
