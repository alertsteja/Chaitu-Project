"""
SLEEP APNEA PROJECT (9th grade)
Question: what happens to the body when breathing stops during sleep?

Install once:  python -m pip install "wfdb<7" scipy matplotlib
Run:           python sleep_apnea_project.py

References
[1] Sleep data: Penzel et al. 2000, https://physionet.org/content/apnea-ecg/1.0.0/
[2] Apnea = no breathing for 10+ seconds: Berry et al. 2012, https://doi.org/10.5664/jcsm.2172
[3] Heart rate variability (HRV): Task Force 1996, https://doi.org/10.1161/01.CIR.93.5.1043
[4] CO2 rise without breathing: Eger 1961, https://doi.org/10.1097/00000542-196105000-00013
[5] "Speed up" nerves in apnea: Somers et al. 1995, https://doi.org/10.1172/JCI118235
[6] Heart slows in apnea: Zwillich et al. 1982, https://doi.org/10.1172/JCI110568
"""
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import wfdb                            # reads PhysioNet files
from scipy.signal import find_peaks    # finds spikes (heartbeats)

FOLDER = Path(__file__).parent
DATA = FOLDER / "data"
FS = 100         # the sensors took 100 readings every second
SECONDS = 300    # we look at 5 minutes at a time


# STEP 1: INPUT DATA - read 5 minutes of one person's sleep [1]
def load(minute):
    files = ["a03.hea", "a03.dat", "a03r.hea", "a03r.dat"]
    if not all((DATA / f).exists() for f in files):     # download only once
        DATA.mkdir(exist_ok=True)
        wfdb.dl_files("apnea-ecg", str(DATA), files)
    start = minute * 60 * FS
    end = start + SECONDS * FS
    heart = wfdb.rdrecord(str(DATA / "a03"), sampfrom=start, sampto=end).p_signal
    lungs = wfdb.rdrecord(str(DATA / "a03r"), sampfrom=start, sampto=end).p_signal
    return heart[:, 0], lungs[:, 2], lungs[:, 3]        # ECG, airflow, oxygen


# STEP 2: LUNGS - breathing makes airflow go up and down.
# If it stays almost flat for 10 seconds, breathing has paused [2].
def find_pauses(airflow):
    paused = np.zeros(SECONDS, dtype=bool)
    for s in range(SECONDS - 9):
        ten_seconds = airflow[s * FS : (s + 10) * FS]
        if ten_seconds.max() - ten_seconds.min() < 0.17:   # normal is about 0.65
            paused[s : s + 10] = True
    return paused


# STEP 3: HEART - each heartbeat is a tall spike in the ECG.
def measure_heart(ecg):
    beats, _ = find_peaks(ecg, height=1.2, distance=40)
    gaps = np.diff(beats) / FS         # seconds between heartbeats
    heart_rate = 60 / gaps             # beats per minute
    hrv = np.std(gaps) * 1000          # how much the gaps change, in ms [3]
    return beats[1:] / FS, heart_rate, hrv


# STEP 4: BRAIN SIMULATION - the recording has no CO2 or nerve data, so we
# estimate them. The CO2 rise is from [4]; we chose the other numbers ourselves.
def simulate(paused):
    co2, speed_up, slow_down = 40, 0.2, 0.3       # normal CO2 is about 40 mmHg
    history = []
    for is_paused in paused:                      # one step = one second
        if is_paused:
            co2 += 5 / 60                         # CO2 builds up
            slow_down += 0.06 * (0.9 - slow_down) # parasympathetic nerves rise [6]
        else:
            co2 += 0.07 * (40 - co2)              # CO2 is breathed out
            slow_down += 0.06 * (0.3 - slow_down) # parasympathetic nerves relax
        alarm = min(1, 0.2 + (co2 - 40) / 4)      # the brainstem senses CO2
        speed_up += 0.2 * (alarm - speed_up)      # sympathetic nerves react [5]
        history.append([co2, speed_up, slow_down])
    return np.array(history)


# STEP 5: RUN IT - compare normal sleep with apnea, and draw the charts
fig, charts = plt.subplots(5, 2, figsize=(13, 11), sharex=True, sharey="row")
for column, (name, minute) in enumerate([("Normal", 160), ("Apnea", 40)]):
    ecg, airflow, oxygen = load(minute)
    paused = find_pauses(airflow)
    beat_times, heart_rate, hrv = measure_heart(ecg)
    sim = simulate(paused)

    print(f"{name}: not breathing {paused.sum()} of {SECONDS} seconds, "
          f"lowest oxygen {oxygen.min():.0f}%, HRV {hrv:.0f} ms")

    seconds = np.arange(SECONDS)
    time = np.arange(SECONDS * FS) / FS
    ax = charts[:, column]
    ax[0].plot(time, airflow)
    ax[1].plot(time, oxygen)
    ax[2].plot(beat_times, heart_rate)
    ax[3].plot(seconds, sim[:, 0], color="#f47230")
    ax[4].plot(seconds, sim[:, 1], color="#f47230", label="Sympathetic (speed up)")
    ax[4].plot(seconds, sim[:, 2], color="#666666", ls="--", label="Parasympathetic (slow down)")
    ax[0].set_title(name)
    ax[4].set_xlabel("Time (seconds)")
    for a in ax:      # gray background = breathing pause
        a.fill_between(seconds, 0, 1, where=paused, step="post", color="#dddddd",
                       transform=a.get_xaxis_transform())

labels = ["LUNGS\nAirflow", "BLOOD\nOxygen (%)", "HEART\nBeats per minute",
          "SIMULATED\nCO2 (mmHg)", "SIMULATED\nNerve activity"]
for chart, label in zip(charts[:, 0], labels):
    chart.set_ylabel(label)
charts[4, 0].legend()
fig.suptitle("Normal sleep and sleep apnea in the same person (gray = breathing pause)")
fig.tight_layout()
fig.savefig(FOLDER / "sleep_apnea_chart.png", dpi=120)
plt.show()
