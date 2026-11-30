# a single integer price calculation keeps live stops and retained standard rate estimates consistent
def PriceUsage(InputTokens: int, CachedTokens: int, OutputTokens: int) -> int:
    if not 0 <= CachedTokens <= InputTokens or OutputTokens < 0:
        raise ValueError("Invalid priced token counters")
    return (InputTokens - CachedTokens) * 1000 + CachedTokens * 50 + OutputTokens * 5000
