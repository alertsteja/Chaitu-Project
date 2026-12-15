"""
SLEEP APNEA DEMO - move the sliders and watch the body react!

Install once:  python -m pip install matplotlib
Run:           python apnea_demo.py

This is a SIMULATION (a simple model), not real patient data and not medical
advice. The real recording is in sleep_apnea_project.py.

References
[1] Apnea = no breathing for 10+ seconds: Berry et al. 2012, https://doi.org/10.5664/jcsm.2172
[2] CO2 rise without breathing: Eger 1961, https://doi.org/10.1097/00000542-196105000-00013
[3] "Speed up" nerves in apnea: Somers et al. 1995, https://doi.org/10.1172/JCI118235
[4] Heart slows in apnea: Zwillich et al. 1982, https://doi.org/10.1172/JCI110568
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.widgets import Slider

SECONDS = 300     # simulate 5 minutes


def simulate(pause_length, breathing_length, start_oxygen, oxygen_drop):
    """Work out what happens in the body, one second at a time."""
    oxygen, co2 = start_oxygen, 40         # normal CO2 is about 40 mmHg
    speed_up, slow_down = 0.2, 0.3         # nerve activity, from 0 to 1
    history = []
    for second in range(SECONDS):
        # Breathe, pause, breathe, pause...
        place_in_cycle = second % (breathing_length + pause_length)
        paused = place_in_cycle >= breathing_length

        # LUNGS
        if paused:
            oxygen = max(40, oxygen - oxygen_drop)     # oxygen is used up
            co2 += 5 / 60                              # CO2 builds up [2]
        else:
            oxygen += 0.15 * (start_oxygen - oxygen)   # both go back to normal
            co2 += 0.07 * (40 - co2)

        # BRAIN: the brainstem senses low oxygen and high CO2
        alarm = min(1, 0.2 + (start_oxygen - oxygen) / 50 + (co2 - 40) / 10)
        speed_up += 0.2 * (alarm - speed_up)           # sympathetic nerves [3]
        target = 0.9 if paused else 0.3
        slow_down += 0.06 * (target - slow_down)       # parasympathetic nerves [4]

        # HEART: one set of nerves speeds it up, the other slows it down
        heart_rate = 85 + 25 * speed_up - 75 * slow_down

        history.append([oxygen, co2, speed_up, slow_down, heart_rate, paused])
    return np.array(history).T             # one row for each measurement


def print_table():
    """Try several pause lengths and print the results for the report."""
    print("Pause (s)  Lowest oxygen (%)  Highest CO2 (mmHg)  Heart rate range (bpm)")
    for pause in [0, 10, 20, 30, 45, 60]:
        oxygen, co2, _, _, heart, _ = simulate(pause, 20, 95, 0.8)
        print(f"{pause:>9}{oxygen.min():>19.0f}{co2.max():>20.1f}"
              f"{heart.min():>17.0f} to {heart.max():.0f}")


def draw(_=None):
    """Redraw the charts. Runs every time a slider moves."""
    values = [slider.val for slider in sliders]
    oxygen, co2, speed_up, slow_down, heart, paused = simulate(*values)
    for ax in charts:
        ax.clear()
        ax.fill_between(range(SECONDS), 0, 1, where=paused == 1, step="post",
                        color="#dddddd", transform=ax.get_xaxis_transform())
    charts[0].plot(oxygen, color="#257de0")
    charts[1].plot(co2, color="#257de0")
    charts[2].plot(speed_up, color="#f47230", label="Sympathetic (speed up)")
    charts[2].plot(slow_down, color="#666666", ls="--", label="Parasympathetic (slow down)")
    charts[3].plot(heart, color="#257de0")

    # Keep the scales fixed so different settings can be compared fairly
    names = ["Oxygen (%)", "CO2 (mmHg)", "Nerve activity", "Heart rate (bpm)"]
    limits = [(35, 102), (39, 50), (0, 1.6), (35, 85)]
    for ax, name, limit in zip(charts, names, limits):
        ax.set_ylabel(name)
        ax.set_ylim(limit)
        ax.set_xlim(0, SECONDS)
    charts[2].legend(loc="upper right", ncol=2, fontsize=8)
    charts[3].set_xlabel("Time (seconds)")

    result = "APNEA (pause of 10+ seconds)" if values[0] >= 10 else "Not apnea"   # [1]
    title.set_text(f"{result}: lowest oxygen {oxygen.min():.0f}%, "
                   f"highest CO2 {co2.max():.1f} mmHg\n(simulation, gray = breathing pause)")
    fig.canvas.draw_idle()


print_table()

fig, charts = plt.subplots(4, 1, figsize=(10, 9), sharex=True)
fig.subplots_adjust(top=0.92, bottom=0.25, left=0.1, right=0.96)
title = fig.suptitle("")

# Each slider: name, smallest value, biggest value, starting value, step size
settings = [("Pause length (s)", 0, 60, 30, 1),
            ("Breathing between pauses (s)", 10, 60, 20, 1),
            ("Starting oxygen (%)", 85, 100, 95, 1),
            ("Oxygen drop (% per s)", 0.2, 1.2, 0.8, 0.1)]
sliders = []
for i, (name, low, high, start, step) in enumerate(settings):
    place = fig.add_axes([0.32, 0.15 - i * 0.035, 0.55, 0.025])
    slider = Slider(place, name, low, high, valinit=start, valstep=step)
    slider.on_changed(draw)
    sliders.append(slider)

draw()
plt.show()
