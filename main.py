from grid import neighbors

cell = (10, 10)
got = set(neighbors(cell))
want = {
    (10, 10),  # wait
    (11, 10),
    (9, 10),
    (10, 11),
    (10, 9),
}

assert got == want, "neighbors(%s) = %s, expected %s" % (cell, got, want)
print("ok: neighbors of", cell, "->", sorted(got))
