# Set up your laptop

Do this once, before Week 1. It takes about 20 minutes, most of it downloading. You need about **6 GB of free disk** and **8 GB of RAM** (16 GB is comfortable).

- [macOS](#macos)
- [Windows](#windows)
- [Check that it worked](#check-that-it-worked)
- [Every week after that](#every-week-after-that)

## macOS

Works on Apple Silicon (M1 to M4) and Intel Macs.

1. **Install Docker Desktop.** Download it from https://www.docker.com/products/docker-desktop/ and pick the right chip: *Apple Silicon* or *Intel* (Apple menu › About This Mac tells you which). Drag it to Applications and open it. Accept the terms; you can skip signing in.
2. **Give Docker enough memory.** Docker Desktop › Settings (gear icon) › Resources › Memory: at least **4 GB**, then *Apply & restart*.
3. **Install Git.** Open Terminal (Spotlight: type *Terminal*) and run `git --version`. If macOS offers to install the command line developer tools, click *Install*.
4. **Get the labs and start them:**

   ```bash
   cd ~/Documents
   git clone https://github.com/maruthiprithivi/is459_labs.git
   cd is459_labs
   ./lab.sh setup
   ```

   If you see `permission denied: ./lab.sh`, run `bash lab.sh setup` instead (this happens when the folder came from a ZIP).

## Windows

Works on Windows 10 (22H2) and Windows 11, on Intel, AMD and ARM laptops.

1. **Install Docker Desktop.** Download it from https://www.docker.com/products/docker-desktop/ and run the installer. Keep **Use WSL 2 instead of Hyper-V** ticked. Restart when asked. Open Docker Desktop and wait for *Engine running* in the bottom-left corner. If it asks you to update WSL, open PowerShell and run `wsl --update`, then restart Docker Desktop.
2. **Check it's in Linux mode.** Right-click the Docker whale icon in the taskbar. If you see *Switch to Linux containers…*, click it. (If it says *Switch to Windows containers…*, you are already fine.)
3. **Install Git.** Download it from https://git-scm.com/download/win and accept the defaults.
4. **Get the labs and start them.** Open **PowerShell** (Start menu: type *PowerShell*), then:

   ```powershell
   cd $HOME\Documents
   git clone https://github.com/maruthiprithivi/is459_labs.git
   cd is459_labs
   powershell -NoProfile -ExecutionPolicy Bypass -File .\lab.ps1 setup
   ```

   The long first line of that last command lets this one script run without changing your computer's settings. To type less each week, you can allow your own scripts once with `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then use `.\lab.ps1 setup`.

**Windows memory.** Docker on Windows uses WSL 2, which takes up to half your RAM by default. On an 8 GB laptop that's tight. If the lab is slow or containers stop with exit code 137, create a file named `.wslconfig` in your user folder (`C:\Users\<you>\.wslconfig`) containing:

```ini
[wsl2]
memory=4GB
```

Then run `wsl --shutdown` in PowerShell and restart Docker Desktop.

**Keep the folder on your own drive.** Clone into `Documents`, not into OneDrive-synced folders or a network drive. OneDrive can lock files while Docker uses them.

## Check that it worked

`setup` ends with:

```text
PASS  Lab is ready

  JupyterLab   http://localhost:8888
  Simulators   http://localhost:8000
```

Open both links in your browser. Then run the full check (a few minutes; it uses its own test data):

| macOS | Windows |
| --- | --- |
| `./lab.sh check` | `.\lab.ps1 check` |

It should end with `All lab steps passed.` If anything fails, run `doctor` and see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Every week after that

```text
1. Start Docker Desktop and wait for "Engine running".
2. In the is459_labs folder:   ./lab.sh update   then   ./lab.sh start      (Windows: .\lab.ps1 …)
3. Run the week's steps:       ./lab.sh step <week> <step>
4. When you're done:           ./lab.sh stop
```

Missed a week? `./lab.sh week 3` (Windows: `.\lab.ps1 week 3`) runs all its steps in order. [LEARNING-PATH.md](LEARNING-PATH.md) shows which weeks build on which.

Week 3 needs MongoDB (about 300 MB more): start with `./lab.sh start 3`. Week 7's real Kafka broker is optional; the lab works without it.

## No Git, or no Docker allowed?

- **No Git:** on https://github.com/maruthiprithivi/is459_labs click **Code › Download ZIP**, unzip it into Documents, and open the folder in Terminal or PowerShell. You'll download a fresh ZIP each week instead of running `update` (copy your `data/` folder across if you want to keep old outputs).
- **Your laptop doesn't allow Docker** (some company-managed laptops): tell the teaching team in Week 1. You can pair with a classmate in class.
