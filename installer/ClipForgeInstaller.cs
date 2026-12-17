using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Net;
using System.Text;

namespace ClipForgeInstaller
{
    internal class Program
    {
        private const string REPO_OWNER = "luanwsantos97";
        private const string REPO_NAME = "clipforge-ai";
        private const string REPO_ZIP_URL = "https://github.com/" + REPO_OWNER + "/" + REPO_NAME + "/archive/refs/heads/main.zip";
        private const string FRONTEND_DIST_URL = "https://github.com/" + REPO_OWNER + "/" + REPO_NAME + "/releases/latest/download/clipforge-frontend-dist.zip";
        private const string PYTHON312_FALLBACK_URL = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe";

        static int Main(string[] args)
        {
            Console.OutputEncoding = Encoding.UTF8;
            Console.Title = "ClipForge AI Studio v2.0 — Instalador Automático";
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12 | (SecurityProtocolType)3072;

            PrintBanner();

            bool unattended = args.Any(a => a.Equals("--yes", StringComparison.OrdinalIgnoreCase) || a.Equals("-y", StringComparison.OrdinalIgnoreCase));
            string defaultDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "ClipForge-AI");
            string installDir = defaultDir;

            if (!unattended)
            {
                Console.WriteLine("Este instalador baixa e configura AUTOMATICAMENTE tudo o que o ClipForge AI precisa:");
                Console.WriteLine("  • Python 3.12 (ambiente isolado .venv312)");
                Console.WriteLine("  • FFmpeg (renderização de vídeo 9:16 e legendas)");
                Console.WriteLine("  • Código mais recente do ClipForge AI + interface compilada");
                Console.WriteLine("  • Dependências (FastAPI, Whisper, yt-dlp, Voz IA, Pillow, NumPy)");
                Console.WriteLine("  • Atalho 'ClipForge AI' na sua Área de Trabalho");
                Console.WriteLine();
                Console.ForegroundColor = ConsoleColor.Cyan;
                Console.Write("Pasta de instalação [Enter para usar " + defaultDir + "]: ");
                Console.ResetColor();
                string input = (Console.ReadLine() ?? "").Trim().Trim('"');
                if (!string.IsNullOrEmpty(input))
                {
                    installDir = input;
                }
            }

            Console.WriteLine();
            Console.WriteLine("Destino: " + installDir);
            Console.WriteLine();

            try
            {
                // 1. Python 3.12
                Step(1, 6, "Verificando / instalando Python 3.12...");
                string pythonExe = EnsurePython312();
                if (string.IsNullOrEmpty(pythonExe) || !File.Exists(pythonExe))
                {
                    Fail("Não foi possível localizar ou instalar o Python 3.12. Instale manualmente em https://www.python.org/downloads/release/python-31210/ marcando 'Add Python to PATH' e rode o instalador novamente.");
                    return 1;
                }
                Ok("Python 3.12 pronto: " + pythonExe);

                // 2. FFmpeg
                Step(2, 6, "Verificando / instalando FFmpeg...");
                EnsureFfmpeg();

                // 3. Baixar código do GitHub (preservando pasta data/ em atualizações!)
                Step(3, 6, "Baixando ClipForge AI v2.0 do GitHub...");
                DownloadAndExtractRepo(installDir);
                Ok("Arquivos do ClipForge AI prontos em: " + installDir);

                // 4. Criar .venv312 e instalar requirements.txt
                Step(4, 6, "Criando ambiente virtual (.venv312) e instalando pacotes Python (pode levar 1-3 min)...");
                string venvDir = Path.Combine(installDir, ".venv312");
                string venvPy = Path.Combine(venvDir, "Scripts", "python.exe");
                if (!File.Exists(venvPy))
                {
                    RunProcess(pythonExe, "-m venv \"" + venvDir + "\"", installDir, true);
                }
                RunProcess(venvPy, "-m pip install --upgrade pip setuptools wheel", installDir, true);
                string reqPath = Path.Combine(installDir, "requirements.txt");
                if (!File.Exists(reqPath))
                {
                    Fail("Arquivo requirements.txt não encontrado em " + installDir);
                    return 1;
                }
                int pipExit = RunProcess(venvPy, "-m pip install -r \"" + reqPath + "\"", installDir, true);
                if (pipExit != 0)
                {
                    Fail("Falha ao instalar dependências Python (pip saiu com código " + pipExit + "). Verifique sua conexão com a internet e tente novamente.");
                    return 1;
                }
                Ok("Todas as dependências Python instaladas!");

                // 5. Interface Web (baixa dist pré-compilado do GitHub Release OU compila com Node.js)
                Step(5, 6, "Configurando interface visual (Frontend)...");
                EnsureFrontendDist(installDir);

                // 6. Atalho na Área de Trabalho
                Step(6, 6, "Criando atalho 'ClipForge AI' na Área de Trabalho...");
                string batPath = Path.Combine(installDir, "Iniciar_ClipForge.bat");
                CreateDesktopShortcut("ClipForge AI", batPath, installDir);
                Ok("Atalho criado na Área de Trabalho!");

                Console.WriteLine();
                Console.ForegroundColor = ConsoleColor.Green;
                Console.WriteLine("================================================================");
                Console.WriteLine("  INSTALAÇÃO CONCLUÍDA COM SUCESSO! 🎉");
                Console.WriteLine("  Pasta : " + installDir);
                Console.WriteLine("  Abrir : Clique em 'ClipForge AI' na Área de Trabalho");
                Console.WriteLine("================================================================");
                Console.ResetColor();
                Console.WriteLine();

                if (!unattended)
                {
                    Console.Write("Deseja abrir o ClipForge AI agora? [S/n]: ");
                    string ans = (Console.ReadLine() ?? "s").Trim().ToLowerInvariant();
                    if (ans == "" || ans == "s" || ans == "sim" || ans == "y" || ans == "yes")
                    {
                        Process.Start(new ProcessStartInfo
                        {
                            FileName = batPath,
                            WorkingDirectory = installDir,
                            UseShellExecute = true
                        });
                    }
                }
                return 0;
            }
            catch (Exception ex)
            {
                Fail("Erro inesperado durante a instalação: " + ex.Message);
                return 1;
            }
        }

        private static void PrintBanner()
        {
            Console.ForegroundColor = ConsoleColor.Magenta;
            Console.WriteLine("================================================================");
            Console.WriteLine("           CLIPFORGE AI STUDIO v2.0 — INSTALADOR                ");
            Console.WriteLine("   Fábrica Local de Cortes, Radar Viral, Séries IA & Posts      ");
            Console.WriteLine("================================================================");
            Console.ResetColor();
            Console.WriteLine();
        }

        private static void Step(int n, int total, string msg)
        {
            Console.ForegroundColor = ConsoleColor.Yellow;
            Console.WriteLine(string.Format("[{0}/{1}] {2}", n, total, msg));
            Console.ResetColor();
        }

        private static void Ok(string msg)
        {
            Console.ForegroundColor = ConsoleColor.Green;
            Console.WriteLine("  ✓ " + msg);
            Console.ResetColor();
        }

        private static void Warn(string msg)
        {
            Console.ForegroundColor = ConsoleColor.DarkYellow;
            Console.WriteLine("  ! " + msg);
            Console.ResetColor();
        }

        private static void Fail(string msg)
        {
            Console.ForegroundColor = ConsoleColor.Red;
            Console.WriteLine();
            Console.WriteLine("  [ERRO] " + msg);
            Console.ResetColor();
            Console.WriteLine();
            Console.WriteLine("Pressione qualquer tecla para fechar...");
            try { Console.ReadKey(); } catch { }
        }

        private static string FindPython312()
        {
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string progFiles = Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles);
            var candidates = new List<string>
            {
                Path.Combine(localApp, "Programs", "Python", "Python312", "python.exe"),
                Path.Combine(progFiles, "Python312", "python.exe"),
                @"C:\Python312\python.exe",
                Path.Combine(localApp, "Programs", "Python", "Python311", "python.exe"),
                Path.Combine(localApp, "Programs", "Python", "Python310", "python.exe"),
            };

            foreach (string c in candidates)
            {
                if (File.Exists(c)) return c;
            }

            // Tenta `py -3.12 -c "import sys; print(sys.executable)"`
            string pyOut = CaptureOutput("py", "-3.12 -c \"import sys; print(sys.executable)\"");
            if (!string.IsNullOrEmpty(pyOut) && File.Exists(pyOut.Trim()))
            {
                return pyOut.Trim();
            }

            // Tenta `python` no PATH se for 3.10, 3.11 ou 3.12
            string verOut = CaptureOutput("python", "-c \"import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}|{sys.executable}')\"");
            if (!string.IsNullOrEmpty(verOut) && verOut.Contains("|"))
            {
                var parts = verOut.Trim().Split('|');
                if (parts.Length == 2 && (parts[0] == "3.12" || parts[0] == "3.11" || parts[0] == "3.10") && File.Exists(parts[1]))
                {
                    return parts[1];
                }
            }

            return null;
        }

        private static string EnsurePython312()
        {
            string found = FindPython312();
            if (!string.IsNullOrEmpty(found)) return found;

            Warn("Python 3.12 não encontrado. Instalando automaticamente via WinGet...");
            if (HasCommand("winget"))
            {
                RunProcess("winget", "install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements --silent", null, true);
                RefreshPathFromRegistry();
                found = FindPython312();
                if (!string.IsNullOrEmpty(found)) return found;
            }

            Warn("Baixando instalador oficial do Python 3.12.10 (python.org)...");
            string tmpExe = Path.Combine(Path.GetTempPath(), "python-3.12.10-amd64.exe");
            using (var wc = new WebClient())
            {
                wc.Headers.Add("User-Agent", "ClipForgeInstaller/2.0");
                wc.DownloadFile(PYTHON312_FALLBACK_URL, tmpExe);
            }
            RunProcess(tmpExe, "/quiet InstallAllUsers=0 PrependPath=1 Include_test=0", null, true);
            try { File.Delete(tmpExe); } catch { }
            RefreshPathFromRegistry();
            return FindPython312();
        }

        private static bool HasFfmpeg()
        {
            if (HasCommand("ffmpeg")) return true;
            string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            string wingetPkgs = Path.Combine(localApp, "Microsoft", "WinGet", "Packages");
            if (Directory.Exists(wingetPkgs))
            {
                try
                {
                    var found = Directory.GetFiles(wingetPkgs, "ffmpeg.exe", SearchOption.AllDirectories);
                    if (found.Length > 0) return true;
                }
                catch { }
            }
            return File.Exists(@"C:\ffmpeg\bin\ffmpeg.exe");
        }

        private static void EnsureFfmpeg()
        {
            if (HasFfmpeg())
            {
                Ok("FFmpeg já instalado!");
                return;
            }
            Warn("FFmpeg não encontrado. Instalando automaticamente via WinGet (Gyan.FFmpeg)...");
            if (HasCommand("winget"))
            {
                RunProcess("winget", "install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements --silent", null, true);
                RefreshPathFromRegistry();
                if (HasFfmpeg())
                {
                    Ok("FFmpeg instalado com sucesso!");
                    return;
                }
            }
            Warn("Não foi possível instalar o FFmpeg automaticamente via WinGet. Você poderá instalá-lo com 'winget install Gyan.FFmpeg'.");
        }

        private static void DownloadAndExtractRepo(string installDir)
        {
            string tmpZip = Path.Combine(Path.GetTempPath(), "clipforge_main_" + Guid.NewGuid().ToString("N").Substring(0, 6) + ".zip");
            string tmpExtract = Path.Combine(Path.GetTempPath(), "clipforge_ext_" + Guid.NewGuid().ToString("N").Substring(0, 6));

            try
            {
                using (var wc = new WebClient())
                {
                    wc.Headers.Add("User-Agent", "ClipForgeInstaller/2.0");
                    wc.DownloadFile(REPO_ZIP_URL, tmpZip);
                }
                ZipFile.ExtractToDirectory(tmpZip, tmpExtract);

                string sourceRoot = tmpExtract;
                string[] subDirs = Directory.GetDirectories(tmpExtract);
                if (subDirs.Length == 1) sourceRoot = subDirs[0];

                Directory.CreateDirectory(installDir);
                CopyDirectoryPreservingData(sourceRoot, installDir);
            }
            finally
            {
                try { if (File.Exists(tmpZip)) File.Delete(tmpZip); } catch { }
                try { if (Directory.Exists(tmpExtract)) Directory.Delete(tmpExtract, true); } catch { }
            }
        }

        private static void CopyDirectoryPreservingData(string srcDir, string dstDir)
        {
            Directory.CreateDirectory(dstDir);
            foreach (string file in Directory.GetFiles(srcDir))
            {
                string name = Path.GetFileName(file);
                File.Copy(file, Path.Combine(dstDir, name), true);
            }
            foreach (string sub in Directory.GetDirectories(srcDir))
            {
                string name = Path.GetFileName(sub);
                // Nunca sobrescreve dados pessoais ou ambiente virtual em atualizações
                if (name.Equals("data", StringComparison.OrdinalIgnoreCase) ||
                    name.Equals(".venv312", StringComparison.OrdinalIgnoreCase) ||
                    name.Equals(".venv", StringComparison.OrdinalIgnoreCase))
                {
                    continue;
                }
                CopyDirectoryPreservingData(sub, Path.Combine(dstDir, name));
            }
        }

        private static void EnsureFrontendDist(string installDir)
        {
            string distIndex = Path.Combine(installDir, "frontend", "dist", "index.html");
            if (File.Exists(distIndex))
            {
                Ok("Interface web já pronta!");
                return;
            }

            // 1. Tenta baixar o bundle pré-compilado do GitHub Release (1 segundo, sem precisar de Node.js!)
            string tmpDistZip = Path.Combine(Path.GetTempPath(), "clipforge_dist_" + Guid.NewGuid().ToString("N").Substring(0, 6) + ".zip");
            try
            {
                using (var wc = new WebClient())
                {
                    wc.Headers.Add("User-Agent", "ClipForgeInstaller/2.0");
                    wc.DownloadFile(FRONTEND_DIST_URL, tmpDistZip);
                }
                string distTarget = Path.Combine(installDir, "frontend", "dist");
                if (Directory.Exists(distTarget)) Directory.Delete(distTarget, true);
                Directory.CreateDirectory(distTarget);
                ZipFile.ExtractToDirectory(tmpDistZip, distTarget);
                if (File.Exists(distIndex))
                {
                    Ok("Interface web pré-compilada instalada com sucesso!");
                    return;
                }
            }
            catch
            {
                // Fallback: compila localmente com Node.js
            }
            finally
            {
                try { if (File.Exists(tmpDistZip)) File.Delete(tmpDistZip); } catch { }
            }

            // 2. Fallback: instala Node.js LTS via WinGet se necessário e compila frontend
            if (!HasCommand("npm"))
            {
                Warn("Instalando Node.js LTS via WinGet para compilar a interface...");
                if (HasCommand("winget"))
                {
                    RunProcess("winget", "install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements --silent", null, true);
                    RefreshPathFromRegistry();
                }
            }

            string feDir = Path.Combine(installDir, "frontend");
            if (HasCommand("npm"))
            {
                RunProcess("cmd.exe", "/c npm install && npm run build", feDir, true);
                if (File.Exists(distIndex))
                {
                    Ok("Interface web compilada com sucesso!");
                    return;
                }
            }
            Warn("Interface frontend não foi compilada automaticamente. Instale Node.js LTS e rode 'npm install && npm run build' dentro de frontend/.");
        }

        private static void CreateDesktopShortcut(string name, string targetPath, string workingDir)
        {
            string desktop = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
            string lnkPath = Path.Combine(desktop, name + ".lnk");
            string ps =
                "$ws = New-Object -ComObject WScript.Shell; " +
                "$s = $ws.CreateShortcut('" + lnkPath.Replace("'", "''") + "'); " +
                "$s.TargetPath = '" + targetPath.Replace("'", "''") + "'; " +
                "$s.WorkingDirectory = '" + workingDir.Replace("'", "''") + "'; " +
                "$s.Description = 'ClipForge AI Studio v2.0'; " +
                "$s.Save();";
            RunProcess("powershell", "-NoProfile -ExecutionPolicy Bypass -Command \"" + ps + "\"", null, false);
        }

        private static bool HasCommand(string cmd)
        {
            try
            {
                var p = Process.Start(new ProcessStartInfo
                {
                    FileName = "where",
                    Arguments = cmd,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    UseShellExecute = false,
                    CreateNoWindow = true
                });
                p.WaitForExit(5000);
                return p.ExitCode == 0;
            }
            catch
            {
                return false;
            }
        }

        private static string CaptureOutput(string file, string args)
        {
            try
            {
                var p = Process.Start(new ProcessStartInfo
                {
                    FileName = file,
                    Arguments = args,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                    UseShellExecute = false,
                    CreateNoWindow = true
                });
                string output = p.StandardOutput.ReadToEnd();
                p.WaitForExit(10000);
                return p.ExitCode == 0 ? output : null;
            }
            catch
            {
                return null;
            }
        }

        private static int RunProcess(string file, string args, string workDir, bool showOutput)
        {
            var psi = new ProcessStartInfo
            {
                FileName = file,
                Arguments = args,
                UseShellExecute = false,
                CreateNoWindow = !showOutput
            };
            if (!string.IsNullOrEmpty(workDir)) psi.WorkingDirectory = workDir;
            var p = Process.Start(psi);
            p.WaitForExit();
            return p.ExitCode;
        }

        private static void RefreshPathFromRegistry()
        {
            try
            {
                string machine = Environment.GetEnvironmentVariable("Path", EnvironmentVariableTarget.Machine) ?? "";
                string user = Environment.GetEnvironmentVariable("Path", EnvironmentVariableTarget.User) ?? "";
                Environment.SetEnvironmentVariable("Path", machine + ";" + user);
            }
            catch { }
        }
    }
}
