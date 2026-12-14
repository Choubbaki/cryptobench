from collections import Counter

# Fréquences approximatives du français (A..Z)
FR = [7.64,0.90,3.26,3.67,14.72,1.07,0.87,0.74,7.53,0.55,0.05,5.46,2.97,
      7.10,5.38,3.02,1.36,6.55,7.95,7.24,6.31,1.63,0.04,0.43,0.31,0.14]
EN = [8.167,1.492,2.782,4.253,12.702,2.228,2.015,6.094,6.966,0.153,
      0.772,4.025,2.406,6.749,7.507,1.929,0.095,5.987,6.327,9.056,
      2.758,0.978,2.360,0.150,1.974,0.074]
LANGUAGE_FREQUENCIES = {"FR": FR, "EN": EN}

def chi2(text: str, freqs=FR) -> float:
    n, cnt = len(text), Counter(text)
    return sum((cnt.get(chr(65 + i), 0) - n * f / 100) ** 2 / (n * f / 100)
               for i, f in enumerate(freqs))

def ioc(text: str) -> float:
    n, cnt = len(text), Counter(text)
    return sum(v * (v - 1) for v in cnt.values()) / (n * (n - 1)) if n > 1 else 0.0
