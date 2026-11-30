import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("chua_attractor.csv")

# Skip the first 2,000 steps to discard startup transient
steady = df.iloc[2000:]

plt.figure(figsize=(8, 6))
plt.plot(steady["V1"], steady["V2"], linewidth=0.4, color="#1f77b4")
plt.title("Chua's Circuit Double-Scroll Attractor (RTL Fixed-Point)")
plt.xlabel("V1 (V)")
plt.ylabel("V2 (V)")
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()