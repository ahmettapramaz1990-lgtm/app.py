"""Stop kancası: pytest veya ruff başarısızsa Claude'u bir kez işe geri gönderir.

İkinci kez başarısız olursa durmasına izin verir ve kullanıcıyı uyarır;
böylece Claude sorunu bildirip karar isteyebilir.
"""

import json
import os
import shutil
import subprocess
import sys

KONTROLLER = {
    "pytest": ["pytest", "-q", "-p", "no:cacheprovider"],
    "ruff check .": ["ruff", "check", "--no-cache", "."],
}
TEST_BULUNAMADI = 5  # pytest'in "hiç test yok" çıkış kodu


def main() -> None:
    girdi = json.load(sys.stdin)
    kok = os.environ.get("CLAUDE_PROJECT_DIR", ".")
    ortam = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    hatalar, dogrulanmayan = [], []

    for ad, komut in KONTROLLER.items():
        if shutil.which(komut[0]) is None:
            dogrulanmayan.append(f"{ad} (kurulu değil)")
            continue
        sonuc = subprocess.run(
            komut, cwd=kok, env=ortam, capture_output=True, text=True, check=False
        )
        if ad == "pytest" and sonuc.returncode == TEST_BULUNAMADI:
            dogrulanmayan.append(f"{ad} (test bulunamadı)")
        elif sonuc.returncode != 0:
            hatalar.append(f"{ad} başarısız:\n{(sonuc.stdout + sonuc.stderr)[-3000:]}")

    if hatalar and not girdi.get("stop_hook_active"):
        print(json.dumps({"decision": "block", "reason": "\n\n".join(hatalar)}))
        return

    uyarilar = []
    if hatalar:
        uyarilar.append("Kontroller hâlâ başarısız.")
    if dogrulanmayan:
        uyarilar.append("Doğrulanmadı: " + ", ".join(dogrulanmayan))
    if uyarilar:
        print(json.dumps({"systemMessage": " ".join(uyarilar)}))


if __name__ == "__main__":
    main()
