# SLEEP APNEA PROJECT - 9th grade
# Question: what happens to the body when breathing stops during sleep?
# Data: Apnea-ECG Database from PhysioNet (https://physionet.org/content/apnea-ecg/1.0.0/)
# Rule: apnea = no breath for 10 seconds or more (Berry et al. 2012, https://doi.org/10.5664/jcsm.2172)
# Install once: python -m pip install "wfdb<7" matplotlib

import warnings                                   # lets us hide warning messages
import wfdb                                       # reads PhysioNet data files
import numpy as np                                # does math on lists of numbers
import matplotlib.pyplot as plt                   # draws charts

warnings.filterwarnings("ignore")                 # hide wfdb's "old function name" warnings
FS = 100                                          # the sensors took 100 readings every second


def load(minute):                                 # reads 5 minutes of sleep, starting at "minute"
    start = minute * 60 * FS                      # change minutes into a reading number
    end = start + 5 * 60 * FS                     # stop 5 minutes later
    record = wfdb.rdrecord("a03r", pn_dir="apnea-ecg", sampfrom=start, sampto=end)  # download from PhysioNet
    airflow = record.p_signal[:, 2]               # column 2 = air moving in and out of the nose
    oxygen = record.p_signal[:, 3]                # column 3 = oxygen in the blood (%)
    return airflow, oxygen                        # send both back


def find_breaths(airflow):                        # finds the moment each breath starts
    below = airflow[:-1] < 0                      # True where the airflow line is below zero
    above = airflow[1:] >= 0                      # True where the next reading is zero or more
    return np.where(below & above)[0] / FS        # line crossed zero going up = a breath, in seconds


fig, charts = plt.subplots(2, 2, figsize=(12, 6), sharey="row")   # 2 rows x 2 columns of charts

for column, (name, minute) in enumerate([("Normal sleep", 160), ("Sleep apnea", 40)]):  # compare 2 times of night
    airflow, oxygen = load(minute)                # get the real data
    breaths = find_breaths(airflow)               # find every breath
    gaps = np.diff(breaths)                       # seconds between one breath and the next
    pauses = np.sum(gaps >= 10)                   # count gaps of 10+ seconds = apnea events
    seconds = np.arange(len(airflow)) / FS        # time of each reading, for the x-axis

    print(f"{name}: {len(breaths)} breaths, {pauses} breathing pauses, "
          f"longest pause {gaps.max():.0f} s, lowest oxygen {oxygen.min():.0f}%")  # show results

    charts[0, column].plot(seconds, airflow)      # top chart: breathing
    charts[0, column].set_title(name)             # name of this column
    charts[1, column].plot(seconds, oxygen, color="red")   # bottom chart: oxygen
    charts[1, column].set_xlabel("Time (seconds)")         # label the x-axis

charts[0, 0].set_ylabel("Airflow")                # label the breathing row
charts[1, 0].set_ylabel("Oxygen (%)")             # label the oxygen row
plt.tight_layout()                                # stop labels from overlapping
plt.show()                                        # open the chart window
