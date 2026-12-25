"""Show an isolated optimum at a price tie and two overlapping cache hits."""

from fractions import Fraction

from orderbatch import keep_counts, prices


def example():
    # Disjoint sides of a mandatory cut at 9. The right and left sides
    # prefer opposite call counts at their price ties.
    reach = (4, 5, 6, 7, 8, 9, 9, 9, 9, 12, 13, 14, 15, 16, 16, 16)
    hits = {(0, 3), (7, 9), (4, 8), (12, 13), (11, 14), (13, 16)}
    right = (4, 4, 6, 1, 5, 1, 1)
    for scale in (4, 2):
        w = tuple(scale * x for x in (3, 3, 4, 4, 5, 4, 6, 2, 4)) + right
        z = prices(reach, hits, w, slack=0)
        print("Price -> (fresh calls, bytes, cuts)")
        for x in (0, 2, 3, 4, Fraction(41, 10)):
            a = z.lookup(x)
            print(x, "->", a.calls, a.volume, a.ends)
        if scale == 4:
            assert z.nodes == (0, 4)
            assert [z.lookup(x).calls for x in (3, 4, 5)] == [4, 3, 2]
            assert [z.lookup(x).volume for x in (3, 4, 5)] == [82, 86, 90]
            assert [z.lookup(x).cost(4) for x in (3, 4, 5)] == [98] * 3
        else:
            assert z.nodes == (0, 2, 4)
            assert [z.lookup(x).calls for x in (1, 3, 5)] == [4, 3, 2]
        assert keep_counts(reach, hits, w, slack=0) == z.after[-1]
    # Both plans use one call and two groups. Sending A costs 1, sending C costs 9.
    a = keep_counts((2, 3, 3), ((0, 2), (1, 3)), (1, 1, 9), slack=0)
    assert a.calls == 1 and a.volume == 1 and a.ends == (1, 3)
    print("A | BC keeps one call and two groups. It costs 1 instead of 9.")


if __name__ == "__main__":
    example()
