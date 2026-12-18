using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;

namespace ClipForgeTray
{
    static class Program
    {
        private const string AppUrl = "http://127.0.0.1:8000";
        private static Mutex _singleInstanceMutex;

        [STAThread]
        static void Main()
        {
            bool createdNew;
            _singleInstanceMutex = new Mutex(true, "Local\\ClipForgeAI_Tray_Singleton", out createdNew);
            if (!createdNew)
            {
                try { Process.Start(new ProcessStartInfo(AppUrl) { UseShellExecute = true }); } catch { }
                return;
            }

            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new TrayAppContext());

            try { _singleInstanceMutex.ReleaseMutex(); } catch { }
        }
    }

    class TrayAppContext : ApplicationContext
    {
        [DllImport("user32.dll", SetLastError = true)]
        private static extern bool DestroyIcon(IntPtr hIcon);

        private readonly string _baseDir;
        private readonly string _cacheDir;
        private readonly string _logPath;
        private readonly string _restartFlag;
        private readonly string _shutdownFlag;

        private readonly NotifyIcon _trayIcon;
        private readonly ContextMenuStrip _menu;
        private readonly ToolStripMenuItem _statusItem;
        private readonly ToolStripMenuItem _openItem;
        private readonly ToolStripMenuItem _toggleItem;
        private readonly ToolStripMenuItem _restartItem;
        private readonly ToolStripMenuItem _logItem;
        private readonly ToolStripMenuItem _exitItem;

        private readonly Icon _iconRunning;
        private readonly Icon _iconStopped;
        private readonly System.Windows.Forms.Timer _watchTimer;

        private Process _serverProc;
        private bool _intentionalStop;
        private bool _exiting;

        public TrayAppContext()
        {
            _baseDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
            _cacheDir = Path.Combine(_baseDir, "data", "cache");
            Directory.CreateDirectory(_cacheDir);
            _logPath = Path.Combine(_cacheDir, "server_tray.log");
            _restartFlag = Path.Combine(_cacheDir, ".restart_requested");
            _shutdownFlag = Path.Combine(_cacheDir, ".shutdown_requested");

            _iconRunning = BuildTrayIcon(true);
            _iconStopped = BuildTrayIcon(false);

            _menu = new ContextMenuStrip();
            _statusItem = new ToolStripMenuItem("● ClipForge AI — Iniciando...") { Enabled = false };
            _openItem = new ToolStripMenuItem("🌐 Abrir no Navegador (127.0.0.1:8000)", null, (s, e) => OpenBrowser());
            _restartItem = new ToolStripMenuItem("🔄 Reiniciar Servidor", null, (s, e) => RestartServer());
            _toggleItem = new ToolStripMenuItem("⏸ Parar Servidor", null, (s, e) => ToggleServer());
            _logItem = new ToolStripMenuItem("📄 Ver Log do Servidor", null, (s, e) => OpenLog());
            _exitItem = new ToolStripMenuItem("⏻ Fechar Tudo (Sair)", null, (s, e) => ExitAll());

            _menu.Items.Add(_statusItem);
            _menu.Items.Add(new ToolStripSeparator());
            _menu.Items.Add(_openItem);
            _menu.Items.Add(_restartItem);
            _menu.Items.Add(_toggleItem);
            _menu.Items.Add(new ToolStripSeparator());
            _menu.Items.Add(_logItem);
            _menu.Items.Add(_exitItem);

            _trayIcon = new NotifyIcon
            {
                Icon = _iconStopped,
                Text = "ClipForge AI Studio v2.0",
                ContextMenuStrip = _menu,
                Visible = true
            };

            _trayIcon.DoubleClick += (s, e) => OpenBrowser();
            _trayIcon.MouseUp += (s, e) =>
            {
                if (e.Button == MouseButtons.Left)
                {
                    try
                    {
                        var mi = typeof(NotifyIcon).GetMethod(
                            "ShowContextMenu",
                            System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic
                        );
                        if (mi != null) mi.Invoke(_trayIcon, null);
                    }
                    catch { }
                }
            };

            _watchTimer = new System.Windows.Forms.Timer { Interval = 700 };
            _watchTimer.Tick += WatchTick;
            _watchTimer.Start();

            StartServer(true);
        }

        private string FindUvicornExe()
        {
            string p1 = Path.Combine(_baseDir, ".venv312", "Scripts", "uvicorn.exe");
            if (File.Exists(p1)) return p1;
            string p2 = Path.Combine(_baseDir, ".venv", "Scripts", "uvicorn.exe");
            if (File.Exists(p2)) return p2;
            return null;
        }

        private bool IsRunning()
        {
            try { return _serverProc != null && !_serverProc.HasExited; }
            catch { return false; }
        }

        private void ClearFlags()
        {
            try { if (File.Exists(_restartFlag)) File.Delete(_restartFlag); } catch { }
            try { if (File.Exists(_shutdownFlag)) File.Delete(_shutdownFlag); } catch { }
        }

        private void StartServer(bool openBrowser)
        {
            if (IsRunning())
            {
                UpdateUiState(true);
                if (openBrowser) OpenBrowser();
                return;
            }

            string uvicorn = FindUvicornExe();
            if (uvicorn == null)
            {
                UpdateUiState(false);
                MessageBox.Show(
                    "Ambiente Python virtual (.venv312) não encontrado nesta pasta.\nExecute o ClipForge_Instalador.exe primeiro.",
                    "ClipForge AI",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Error
                );
                return;
            }

            ClearFlags();
            _intentionalStop = false;

            // Encerra qualquer uvicorn antigo preso na porta 8000 antes de subir
            KillStrayPort8000();

            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = uvicorn,
                    Arguments = "backend.api.main:app --host 127.0.0.1 --port 8000",
                    WorkingDirectory = _baseDir,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true
                };
                psi.EnvironmentVariables["CLIPFORGE_TRAY_MANAGED"] = "1";
                psi.EnvironmentVariables["PYTHONUTF8"] = "1";

                var proc = new Process { StartInfo = psi, EnableRaisingEvents = true };
                proc.OutputDataReceived += (s, e) => AppendLog(e.Data);
                proc.ErrorDataReceived += (s, e) => AppendLog(e.Data);

                File.WriteAllText(_logPath, "[" + DateTime.Now.ToString("HH:mm:ss") + "] Iniciando ClipForge AI...\r\n");
                proc.Start();
                proc.BeginOutputReadLine();
                proc.BeginErrorReadLine();
                _serverProc = proc;

                UpdateUiState(true);

                // Aguarda /api/health em background e abre o navegador
                ThreadPool.QueueUserWorkItem(_ =>
                {
                    bool ready = WaitForHealth(25000);
                    if (_exiting) return;
                    if (ready)
                    {
                        if (openBrowser) OpenBrowser();
                        try
                        {
                            _trayIcon.ShowBalloonTip(
                                3500,
                                "ClipForge AI Studio v2.0",
                                "Servidor rodando em http://127.0.0.1:8000.\nClique neste ícone para abrir, reiniciar ou fechar.",
                                ToolTipIcon.Info
                            );
                        }
                        catch { }
                    }
                });
            }
            catch (Exception ex)
            {
                UpdateUiState(false);
                AppendLog("[ERRO] " + ex.Message);
                MessageBox.Show("Falha ao iniciar o ClipForge AI:\n" + ex.Message, "ClipForge AI", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void StopServer()
        {
            _intentionalStop = true;
            if (_serverProc != null)
            {
                try
                {
                    if (!_serverProc.HasExited)
                    {
                        KillProcessTree(_serverProc.Id);
                        _serverProc.WaitForExit(3000);
                    }
                }
                catch { }
                try { _serverProc.Dispose(); } catch { }
                _serverProc = null;
            }
            KillStrayPort8000();
            UpdateUiState(false);
        }

        private void RestartServer()
        {
            _statusItem.Text = "🔄 ClipForge AI — Reiniciando...";
            StopServer();
            Thread.Sleep(500);
            StartServer(false);
        }

        private void ToggleServer()
        {
            if (IsRunning())
            {
                StopServer();
                try
                {
                    _trayIcon.ShowBalloonTip(
                        2500,
                        "ClipForge AI Parado",
                        "Servidor pausado (0% de CPU/RAM). Clique neste ícone e escolha 'Iniciar Servidor' quando quiser voltar.",
                        ToolTipIcon.Info
                    );
                }
                catch { }
            }
            else
            {
                StartServer(true);
            }
        }

        private void WatchTick(object sender, EventArgs e)
        {
            if (_exiting) return;

            bool alive = IsRunning();
            if (!alive && _serverProc != null)
            {
                try { _serverProc.Dispose(); } catch { }
                _serverProc = null;

                if (File.Exists(_restartFlag))
                {
                    ClearFlags();
                    StartServer(false);
                    return;
                }
                if (File.Exists(_shutdownFlag))
                {
                    ClearFlags();
                    ExitAll();
                    return;
                }
                if (!_intentionalStop)
                {
                    UpdateUiState(false);
                }
            }
        }

        private void UpdateUiState(bool running)
        {
            _trayIcon.Icon = running ? _iconRunning : _iconStopped;
            _trayIcon.Text = running
                ? "ClipForge AI — Rodando (clique para menu)"
                : "ClipForge AI — Parado (clique para iniciar)";
            _statusItem.Text = running
                ? "🟢 ClipForge AI — Rodando (porta 8000)"
                : "🔴 ClipForge AI — Parado";
            _toggleItem.Text = running ? "⏸ Parar Servidor" : "▶ Iniciar Servidor";
            _openItem.Enabled = running;
        }

        private void OpenBrowser()
        {
            try
            {
                Process.Start(new ProcessStartInfo("http://127.0.0.1:8000") { UseShellExecute = true });
            }
            catch { }
        }

        private void OpenLog()
        {
            try
            {
                if (!File.Exists(_logPath)) File.WriteAllText(_logPath, "Nenhum log registrado ainda.\r\n");
                Process.Start(new ProcessStartInfo("notepad.exe", "\"" + _logPath + "\"") { UseShellExecute = true });
            }
            catch { }
        }

        private void ExitAll()
        {
            _exiting = true;
            _watchTimer.Stop();
            StopServer();
            _trayIcon.Visible = false;
            _trayIcon.Dispose();
            Application.Exit();
        }

        private bool WaitForHealth(int timeoutMs)
        {
            var sw = Stopwatch.StartNew();
            while (sw.ElapsedMilliseconds < timeoutMs && !_exiting)
            {
                try
                {
                    var req = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8000/api/health");
                    req.Timeout = 1500;
                    using (var resp = (HttpWebResponse)req.GetResponse())
                    {
                        if ((int)resp.StatusCode == 200) return true;
                    }
                }
                catch { }
                Thread.Sleep(450);
            }
            return false;
        }

        private void AppendLog(string line)
        {
            if (string.IsNullOrEmpty(line)) return;
            try
            {
                File.AppendAllText(_logPath, line + "\r\n");
            }
            catch { }
        }

        private static void KillProcessTree(int pid)
        {
            try
            {
                var p = Process.Start(new ProcessStartInfo
                {
                    FileName = "taskkill",
                    Arguments = "/PID " + pid + " /T /F",
                    UseShellExecute = false,
                    CreateNoWindow = true
                });
                if (p != null) p.WaitForExit(3000);
            }
            catch { }
        }

        private static bool IsPort8000Open()
        {
            try
            {
                using (var client = new System.Net.Sockets.TcpClient())
                {
                    var ar = client.BeginConnect("127.0.0.1", 8000, null, null);
                    bool ok = ar.AsyncWaitHandle.WaitOne(120);
                    if (ok && client.Connected)
                    {
                        client.EndConnect(ar);
                        return true;
                    }
                }
            }
            catch { }
            return false;
        }

        private static void KillStrayPort8000()
        {
            if (!IsPort8000Open()) return;
            try
            {
                var psi = new ProcessStartInfo
                {
                    FileName = "powershell",
                    Arguments = "-NoProfile -WindowStyle Hidden -Command \"Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }\"",
                    UseShellExecute = false,
                    CreateNoWindow = true
                };
                var p = Process.Start(psi);
                if (p != null) p.WaitForExit(3500);
            }
            catch { }
        }

        private static Icon BuildTrayIcon(bool running)
        {
            using (var bmp = new Bitmap(32, 32))
            using (var g = Graphics.FromImage(bmp))
            {
                g.SmoothingMode = SmoothingMode.AntiAlias;
                g.Clear(Color.Transparent);

                // Fundo arredondado roxo (ativo) ou grafite (parado)
                Color c1 = running ? Color.FromArgb(139, 92, 246) : Color.FromArgb(75, 85, 99);
                Color c2 = running ? Color.FromArgb(192, 38, 211) : Color.FromArgb(55, 65, 81);
                using (var brush = new LinearGradientBrush(new Rectangle(0, 0, 32, 32), c1, c2, 45f))
                using (var path = RoundedRect(new Rectangle(2, 2, 28, 28), 8))
                {
                    g.FillPath(brush, path);
                }

                // Letras "CF" nítidas
                using (var font = new Font("Segoe UI", 11f, FontStyle.Bold, GraphicsUnit.Pixel))
                using (var sf = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center })
                {
                    g.DrawString("CF", font, Brushes.White, new RectangleF(1, 2, 30, 28), sf);
                }

                // Bolinha de status no canto inferior direito (verde=rodando, vermelha=parado)
                Color dot = running ? Color.FromArgb(52, 211, 153) : Color.FromArgb(248, 113, 113);
                using (var borderBrush = new SolidBrush(Color.FromArgb(24, 24, 27)))
                using (var dotBrush = new SolidBrush(dot))
                {
                    g.FillEllipse(borderBrush, 20, 20, 11, 11);
                    g.FillEllipse(dotBrush, 21.5f, 21.5f, 8f, 8f);
                }

                IntPtr hIcon = bmp.GetHicon();
                Icon clone = (Icon)Icon.FromHandle(hIcon).Clone();
                DestroyIcon(hIcon);
                return clone;
            }
        }

        private static GraphicsPath RoundedRect(Rectangle b, int r)
        {
            int d = r * 2;
            var p = new GraphicsPath();
            p.AddArc(b.X, b.Y, d, d, 180, 90);
            p.AddArc(b.Right - d, b.Y, d, d, 270, 90);
            p.AddArc(b.Right - d, b.Bottom - d, d, d, 0, 90);
            p.AddArc(b.X, b.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }
    }
}
