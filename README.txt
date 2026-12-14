Hypoxia & HRV Studio V0.9.2

Launcher v1.0 | Development | Windows x64, Python 3.12.10
Use the existing .venv-dev. START.bat --full is required before first use and after
a configuration change or failed check. START.bat --check tests the last full
marker, exact versions and local imports. START.bat opens studio.py in a separate
process. Unlike the old isolated startup, normal Python startup rules apply.
Use a trusted shell without PYTHONHOME or PYTHONPATH overrides. LAUNCHER_PYTHON
can select a trusted python.exe in that shell. START never installs packages.
SETUP.bat only verifies an existing environment. Do not create a replacement
without separate authorization. START_legacy.bat calls verify_env_legacy.py.
The legacy marker is independent and cannot replace a Launcher full check.

Local launcher_config.json is excluded from Git. Recreate it as UTF-8 if needed.
{
 "environment": ".venv-dev", "python": "3.12.10", "architecture": "win-amd64",
 "requirements": "requirements.txt", "entry": "studio.py", "installer": "pip",
 "allowed_helpers": ["pip"],
 "imports": ["bleak","contourpy","cycler","fontTools","kiwisolver","matplotlib","mutagen","narwhals","numpy","packaging","PIL","plotly","pygame","pyparsing","dateutil","scipy","typing_extensions","tzdata","winrt.runtime","winrt.windows.devices.bluetooth","winrt.windows.devices.bluetooth.advertisement","winrt.windows.devices.bluetooth.genericattributeprofile","winrt.windows.devices.enumeration","winrt.windows.devices.radios","winrt.windows.foundation","winrt.windows.foundation.collections","winrt.windows.storage.streams","mutagen.mp3"]
}

Use synthetic data only in the isolated .test-data workspace. Do not connect
real devices during tests. Keep personal measurements and credentials outside
Development. The user-specific config.local.json is separate from the launcher
profile. Missing or invalid settings fall back to local development storage.
The original .venv is a recovery copy. Do not remove it or run legacy setup.

Windows, Python 3.12.10 x64. START.bat verifies the local environment offline.
For repairs use only approved versions from verified wheels. Back up affected files first.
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
Dark UI and HTML report; live 120-second normalized PRV spectrum (peak = 1, not a coherence score). Start session, optionally use saved personal baseline or record five quiet minutes and Set baseline. Stop & Save stops audio and guide and saves the complete CSV. Development baseline data belongs only in the isolated test storage. The ANS classification remains experimental and conservative during guided breathing and desaturation. Windows BLE/audio testing is still required.


V0.7.1: Reporting table dark row backgrounds, readable selection, larger colored totals and two decimal daily averages; dark notebook tabs. No changes to measurement calculations or default folder.

V0.7.2: Reporting: double-click a session or select Open report. Existing matching HTML is reused; missing HTML is generated beside CSV. Regenerate report replaces HTML using the current report engine and 90% threshold.

V0.7.3: shared Baseline directory next to the measurements folder; migrates old personal_baseline.json without deleting it; archives each new baseline and loads latest active reference. Archives contain derived reference values, not raw PPG.

V0.8.1: Yellow recording button, independent elapsed session clock, automatic Stop & Save on BLE disconnect.

V0.8.2: Baseline change cards use blue for parasympathetic-like direction, orange for sympathetic-like direction, gray for missing or neutral (within 10% or 3 bpm). Display heuristic only; no change to ANS classification or reports.
