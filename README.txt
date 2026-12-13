Hypoxia & HRV Studio V0.9.2
Windows, Python 3.12.10 x64. START.bat verifies the local environment offline.
Setup: python -m venv .venv-dev then .venv-dev\Scripts\python.exe -m pip install -r requirements.txt
START.bat --check tests versions and imports. START.bat --full also verifies hashed package files inside site-packages and runs pip check.
Manual repair: close Studio, find the reported package's exact pin in requirements.txt, then replace PACKAGE==VERSION below with that pin.
.venv-dev\Scripts\python.exe -m pip install --no-deps --force-reinstall "PACKAGE==VERSION"
Run START.bat --full again. No automatic installation occurs.
Development uses .test-data only. Choose folders and audio inside it. Folder selection lasts for this session.
Optional config.local.json follows config.example.json. The development field is a relative subfolder. Only a separate Stable directory uses absolute stable paths. Never publish local config.
Connect Airvana, Start session, Stop session, Save CSV. HTML report: choose saved CSV or Cancel to use current rows, then select output HTML. Plotly is embedded for offline viewing.
Guide audio runs on a separate thread; tick and phase settings are captured at guide start. Stop and restart to apply changes. Marker saves position and name next to audio in .markers.json; Edit markers accepts JSON pairs [seconds,name].
Resonance test: five 5-minute stages, comfortable breathing only, no holds. Highest coherence is a screening result, not a clinical optimum.
PRV is derived from PPG, not ECG HRV. SpO2 deficit is threshold-relative, not clinical hypoxic burden or tissue hypoxia. Not a medical safety monitor.
Known limitations: no custom WAV cue import, profile saving, fine-tuning wizard, dedicated alarms or PDF export yet. Marker timing is sampled at UI refresh; report trend windows can overlap phase transitions. Windows BLE/audio not tested here.

V0.5: CSV/HTML timestamp names, configurable persistent folder, six-color SpO2 curve, marker lines, experimental ANS trend. Set baseline after five minutes of quiet natural breathing. ANS uses relative RMSSD and pulse only; during guided/audio breathing or low saturation it is deliberately undetermined. Not a clinical classifier. Remaining advanced metrics and phase-specific ANS report are not implemented.

V0.5.1: integer elapsed phase counter; ANS explains uncertainty and shows relative RMSSD/pulse during guided breathing when valid. No autonomic classification during guided breathing or low SpO2.

V0.6
Dark UI and HTML report; live 120-second normalized PRV spectrum (peak = 1, not a coherence score). Start session, optionally use saved personal baseline or record five quiet minutes and Set baseline. Stop & Save stops audio and guide and saves the complete CSV. Personal baseline is stored locally in personal_baseline.json next to studio.py; copy this file when migrating versions. The ANS classification remains experimental and conservative during guided breathing and desaturation. Windows BLE/audio testing is still required.


V0.7.1: Reporting table dark row backgrounds, readable selection, larger colored totals and two decimal daily averages; dark notebook tabs. No changes to measurement calculations or default folder.

V0.7.2: Reporting: double-click a session or select Open report. Existing matching HTML is reused; missing HTML is generated beside CSV. Regenerate report replaces HTML using the current report engine and 90% threshold.

V0.7.3: shared Baseline directory next to the measurements folder; migrates old personal_baseline.json without deleting it; archives each new baseline and loads latest active reference. Archives contain derived reference values, not raw PPG.

V0.8.1: Yellow recording button, independent elapsed session clock, automatic Stop & Save on BLE disconnect.

V0.8.2: Baseline change cards use blue for parasympathetic-like direction, orange for sympathetic-like direction, gray for missing or neutral (within 10% or 3 bpm). Display heuristic only; no change to ANS classification or reports.
