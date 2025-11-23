import subprocess

REQ_FILE = "requirements.txt"

def install_from_requirements(file_path):
    print(f"📦 Reading dependencies from {file_path}...")

    with open(file_path, "r") as f:
        packages = [line.strip() for line in f if line.strip() and not line.startswith("#")]

    for pkg in packages:
        print(f"\n➡ Installing: {pkg}")
        subprocess.call(["pip", "install", pkg])

    print("\n✅ All dependencies installed successfully!")

if __name__ == "__main__":
    install_from_requirements(REQ_FILE)
