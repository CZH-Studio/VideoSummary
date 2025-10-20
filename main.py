import subprocess

from server.utils import SERVER_CONFIG


processes = []
try:
    for name, service in SERVER_CONFIG.items():
        p = subprocess.Popen(
            service["cmd"],
            shell=True,
        )
        processes.append(p)
    for p in processes:
        p.wait()
except KeyboardInterrupt:
    print("KeyboardInterrupt")
    for p in processes:
        p.terminate()

