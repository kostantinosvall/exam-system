"""
exp_6_timing.py
---------------
Μετρήσεις που ΕΞΑΡΤΩΝΤΑΙ ΑΠΟ ΤΟ ΜΗΧΑΝΗΜΑ:

  * Πίνακας 6.1: στοιχεία του υπολογιστή (λειτουργικό, επεξεργαστής, μνήμη, Python).
  * Πίνακας 6.7: χρόνος εκτέλεσης του αλγορίθμου για τράπεζες 50–5.000 ερωτήσεων.
  * Ενότητα 6.4.1: χρόνος του κατακερματισμού κωδικού PBKDF2-SHA256.

Τα νούμερα αυτά διαφέρουν από υπολογιστή σε υπολογιστή, γι' αυτό πρέπει
να τρέξει στον υπολογιστή που θα δηλωθεί στον Πίνακα 6.1. Κλείστε τα άλλα
βαριά προγράμματα πριν την εκτέλεση.

Εκτέλεση (από τον φάκελο tools/):
    python exp_6_timing.py
"""
import hashlib
import json
import os
import platform
import random
import statistics as st
import sys
import time

from common import Q, generate

RUNS = 100
BANK_SIZES = [50, 100, 500, 1000, 5000]
PBKDF2_REPEATS = 10


def total_ram_gb():
    """Συνολική μνήμη σε GB, χωρίς εξωτερικές βιβλιοθήκες (Windows, Linux, macOS)."""
    try:
        if sys.platform == 'win32':
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                            ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                            ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                            ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                            ('sullAvailExtendedVirtual', ctypes.c_ulonglong)]
            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.ullTotalPhys / 1024 ** 3, 1)
        return round(os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1024 ** 3, 1)
    except Exception:
        return None


def cpu_name():
    try:
        if sys.platform.startswith('linux'):
            for line in open('/proc/cpuinfo', encoding='utf-8'):
                if line.startswith('model name'):
                    return line.split(':', 1)[1].strip()
        if sys.platform == 'darwin':
            import subprocess
            return subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'],
                                  capture_output=True, text=True).stdout.strip()
    except Exception:
        pass
    return platform.processor() or platform.machine()


def pbkdf2_iterations():
    """Οι επαναλήψεις που χρησιμοποιεί το εγκατεστημένο Django (αν υπάρχει)."""
    try:
        from django.contrib.auth.hashers import PBKDF2PasswordHasher
        return PBKDF2PasswordHasher.iterations, 'από το εγκατεστημένο Django'
    except Exception:
        return 1_000_000, 'προεπιλογή του Django 5.2 (το Django δεν βρέθηκε)'


def main():
    machine = {
        'os': f'{platform.system()} {platform.release()} ({platform.machine()})',
        'cpu': cpu_name(),
        'cores': os.cpu_count(),
        'ram_gb': total_ram_gb(),
        'python': platform.python_version(),
    }

    random.seed(2026)
    timing = {}
    for n in BANK_SIZES:
        bank = [Q(i, random.uniform(0, 10)) for i in range(n)]
        times = []
        for _ in range(RUNS):
            t0 = time.perf_counter()
            generate(bank, 'medium')
            times.append((time.perf_counter() - t0) * 1000)
        timing[str(n)] = {'mean_ms': round(st.mean(times), 3), 'max_ms': round(max(times), 3)}

    iterations, source = pbkdf2_iterations()
    times = []
    for _ in range(PBKDF2_REPEATS):
        t0 = time.perf_counter()
        hashlib.pbkdf2_hmac('sha256', b'kodikos123', b'saltsaltsalt1234', iterations)
        times.append((time.perf_counter() - t0) * 1000)
    pbkdf2 = {'iterations': iterations, 'source': source,
              'mean_ms': round(st.mean(times), 1), 'max_ms': round(max(times), 1)}

    out = {'machine': machine, 'algorithm_timing': timing, 'pbkdf2': pbkdf2}
    os.makedirs('results', exist_ok=True)
    with open('results/timing.json', 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print('Πίνακας 6.1 – Στοιχεία υπολογιστή')
    print(f'  Λειτουργικό: {machine["os"]}')
    print(f'  Επεξεργαστής: {machine["cpu"]}, {machine["cores"]} λογικοί πυρήνες')
    print(f'  Μνήμη: {machine["ram_gb"]} GB')
    print(f'  Python: {machine["python"]}')
    print(f'\nΠίνακας 6.7 – Χρόνος αλγορίθμου ({RUNS} εκτελέσεις ανά μέγεθος)')
    for n, r in timing.items():
        print(f'  τράπεζα {n:>5}: μέσος {r["mean_ms"]:.3f} ms, μέγιστος {r["max_ms"]:.3f} ms')
    print(f'\nΕνότητα 6.4.1 – PBKDF2-SHA256, {iterations:,} επαναλήψεις ({source})')
    print(f'  μέσος {pbkdf2["mean_ms"]} ms, μέγιστος {pbkdf2["max_ms"]} ms ({PBKDF2_REPEATS} επαναλήψεις)')
    print('\nΑποθηκεύτηκε: results/timing.json')


if __name__ == '__main__':
    main()
