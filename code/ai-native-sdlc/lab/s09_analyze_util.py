def wilson(k, n, z=1.96):
    """Share with a 95% Wilson interval."""
    if not n: return dict(k=k, n=0, share=None, lo=None, hi=None)
    p = k / n; c = (p + z*z/(2*n)) / (1 + z*z/n); h = z * ((p*(1-p)/n + z*z/(4*n*n))**.5) / (1 + z*z/n)
    return dict(k=k, n=n, share=round(p, 4), lo=round(max(0, c-h), 4), hi=round(c+h, 4))
