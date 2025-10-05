import sys
import subprocess
import tkinter as tk
from tkinter import messagebox

# 定义程序所需的依赖包列表
REQUIRED_PACKAGES = ['google-cloud-texttospeech', 'pydub', 'requests']

# --- 依赖自检和自安装逻辑 ---
def install_missing_packages(packages_to_install):
    """尝试使用 pip 安装缺失的依赖包"""
    
    messagebox.showinfo("开始安装", f"程序将尝试安装以下依赖包：{', '.join(packages_to_install)}。\n\n此操作需要网络连接和 'pip' 命令的执行权限。")
    
    for package in packages_to_install:
        try:
            # 使用 sys.executable 确保我们使用正确的 Python 解释器的 pip
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        except subprocess.CalledProcessError:
            messagebox.showerror("安装错误", f"无法安装依赖包: {package}。请检查网络连接或权限，然后手动运行 'pip install {package}'。")
            sys.exit(1) # 如果安装失败，则退出
    
    messagebox.showinfo("安装成功", "所有依赖安装成功。请重新启动程序以加载新安装的库。")
    sys.exit(0)

# 尝试导入所有必要的库。如果失败，则进入依赖安装流程。
try:
    import os
    import re
    import io
    import platform
    import threading
    from tkinter import filedialog, ttk
    
    # 外部库
    import requests
    import zipfile
    import tarfile
    from pydub import AudioSegment

    # Google Cloud 库
    from google.cloud import texttospeech
    
except ImportError as e:
    # 依赖缺失时，初始化 Tkinter 环境以显示消息框
    # 必须在失败时导入，否则 PyInstaller 可能会混淆依赖关系
    temp_root = tk.Tk()
    temp_root.withdraw() # 隐藏主窗口
    
    if messagebox.askyesno(
        "缺少依赖",
        f"检测到缺少依赖包 ({str(e)})。是否自动安装所有依赖包 ({', '.join(REQUIRED_PACKAGES)})？"
    ):
        install_missing_packages(REQUIRED_PACKAGES)
    else:
        messagebox.showerror("错误", "依赖包未安装，程序无法启动。")
        sys.exit(1) # 用户选择不安装，退出程序

# --- 依赖检查通过，继续执行程序逻辑 ---

# ====================
# 配置部分 (TTS 客户端和语音配置)
# ... (其余代码保持不变) ...
# ====================

tts_client = texttospeech.TextToSpeechClient()

# 英文配置：最高质量的 Neural2 女声 (en-US-Neural2-G)
ENGLISH_VOICE = texttospeech.VoiceSelectionParams(
    language_code="en-US",
    name="en-US-Neural2-G",
)
ENGLISH_AUDIO_CONFIG = texttospeech.AudioConfig(
    audio_encoding=texttospeech.AudioEncoding.MP3
)

# 中文配置：兼容性最高的 Standard 女声 (cmn-CN-Standard-A)
CHINESE_VOICE = texttospeech.VoiceSelectionParams(
    language_code="zh-CN",
    name="cmn-CN-Standard-A",
)
CHINESE_AUDIO_CONFIG = texttospeech.AudioConfig(
    audio_encoding=texttospeech.AudioEncoding.MP3
)

# 自动 FFmpeg 安装目录
FFMPEG_DIR = os.path.join(os.getcwd(), "ffmpeg_bin")

# ====================
# FFmpeg 自动安装功能 (保持不变)
# ====================

def find_executable_dir(root_dir, name):
    """递归查找包含特定可执行文件的目录"""
    for dirpath, dirnames, filenames in os.walk(root_dir):
        if name in filenames or name + '.exe' in filenames:
            return dirpath
    return None

def ensure_ffmpeg_is_available(app_instance):
    """
    检查 FFmpeg/FFprobe 是否存在，如果不存在，则提示用户下载和设置。
    """
    ffmpeg_name = 'ffmpeg' + ('.exe' if sys.platform == 'win32' else '')
    ffprobe_name = 'ffprobe' + ('.exe' if sys.platform == 'win32' else '')
    
    bin_dir = find_executable_dir(FFMPEG_DIR, 'ffmpeg')
    
    if bin_dir and os.path.exists(os.path.join(bin_dir, ffmpeg_name)):
        os.environ["PATH"] += os.pathsep + bin_dir
        os.environ["FFMPEG_PATH"] = os.path.join(bin_dir, ffmpeg_name)
        os.environ["FFPROBE_PATH"] = os.path.join(bin_dir, ffprobe_name)
        return True

    if not messagebox.askyesno(
        "FFmpeg 缺失",
        "音频处理依赖 FFmpeg，它似乎缺失。\n是否允许自动下载和配置 FFmpeg 到您的应用目录？(约 60-100MB)"
    ):
        return False

    system = sys.platform
    
    if system == 'win32':
        FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
        archive_format = 'zip'
    elif system == 'darwin':
        FFMPEG_URL = "https://evermeet.cx/ffmpeg/ffmpeg-6.1.1.zip"
        archive_format = 'zip'
    elif system.startswith('linux'):
        FFMPEG_URL = "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
        archive_format = 'tar.xz'
    else:
        messagebox.showerror("错误", f"不支持您的操作系统: {system}。请手动安装 FFmpeg。")
        return False
        
    archive_path = os.path.join(os.getcwd(), f"ffmpeg_archive.{archive_format.split('.')[-1]}")
    
    try:
        app_instance.status_text.set("正在下载 FFmpeg (请稍候)...")
        app_instance.master.update()
        
        os.makedirs(FFMPEG_DIR, exist_ok=True)
        
        with requests.get(FFMPEG_URL, stream=True, timeout=300) as r:
            r.raise_for_status()
            with open(archive_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        
        app_instance.status_text.set("正在解压文件...")
        app_instance.master.update()

        if archive_format == 'zip':
            with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                zip_ref.extractall(FFMPEG_DIR)
        
        elif archive_format == 'tar.xz':
            with tarfile.open(archive_path, 'r:xz') as tar_ref:
                tar_ref.extractall(FFMPEG_DIR)

        bin_dir = find_executable_dir(FFMPEG_DIR, 'ffmpeg')
        
        if bin_dir:
            os.environ["PATH"] += os.pathsep + bin_dir
            os.environ["FFMPEG_PATH"] = os.path.join(bin_dir, ffmpeg_name)
            os.environ["FFPROBE_PATH"] = os.path.join(bin_dir, ffprobe_name)
            
            os.remove(archive_path)
            messagebox.showinfo("FFmpeg 配置成功", f"FFmpeg 已成功配置。")
            return True
        else:
            messagebox.showerror("错误", "解压成功，但无法在文件中定位 ffmpeg/ffprobe 可执行文件。")
            return False

    except Exception as e:
        messagebox.showerror("下载/安装错误", f"FFmpeg 自动安装失败。\n错误详情: {e}")
        return False
    finally:
        app_instance.reset_gui_state()

# ====================
# 核心功能：TTS 和语言检测 (保持不变)
# ====================

def detect_language(text):
    chinese_count = len(re.findall(r'[\u4e00-\u9fff]', text))
    total_chars = len(text)
    if total_chars > 0 and chinese_count / total_chars > 0.15:
        return "zh"
    return "en"


def synthesize_text(text, lang_code):
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    if lang_code == "zh":
        voice = CHINESE_VOICE
        audio_config = CHINESE_AUDIO_CONFIG
    else:
        voice = ENGLISH_VOICE
        audio_config = ENGLISH_AUDIO_CONFIG

    response = tts_client.synthesize_speech(
        input=synthesis_input, voice=voice, audio_config=audio_config
    )
    
    return AudioSegment.from_file(io.BytesIO(response.audio_content), format="mp3")


# ====================
# GUI 类 (保持不变)
# ====================

class AudioGeneratorApp:
    def __init__(self, master):
        self.master = master
        master.title("GRE 词汇音频生成器")

        style = ttk.Style()
        style.configure('TButton', font=('Helvetica', 10), padding=5)
        style.configure('TLabel', font=('Helvetica', 10), padding=5)

        self.input_file_path = tk.StringVar(value="请选择输入文本文件 (如: gre_mixed_content.txt)")
        self.output_file_path = tk.StringVar(value="请选择输出音频文件 (如: gre_study_audio.mp3)")
        self.reflection_pause = tk.StringVar(value="3000")
        self.separator_pause = tk.StringVar(value="500")
        self.status_text = tk.StringVar(value="等待开始...")

        self.create_widgets()

    def create_widgets(self):
        ttk.Label(self.master, text="输入文件路径:").grid(row=0, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.input_file_path, width=50, state='readonly').grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(self.master, text="浏览...", command=self.browse_input_file).grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(self.master, text="输出文件路径:").grid(row=1, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.output_file_path, width=50, state='readonly').grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(self.master, text="浏览...", command=self.browse_output_file).grid(row=1, column=2, padx=5, pady=5)

        ttk.Label(self.master, text="中文后思考时间 (ms):").grid(row=2, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.reflection_pause, width=15).grid(row=2, column=1, sticky="w", padx=5, pady=5)

        ttk.Label(self.master, text="段落分隔时间 (ms):").grid(row=3, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.separator_pause, width=15).grid(row=3, column=1, sticky="w", padx=5, pady=5)

        ttk.Label(self.master, text="状态:").grid(row=4, column=0, sticky="w")
        ttk.Label(self.master, textvariable=self.status_text, foreground="blue").grid(row=4, column=1, sticky="w", padx=5, pady=10)

        self.start_button = ttk.Button(self.master, text="🚀 开始生成音频", command=self.start_synthesis_thread)
        self.start_button.grid(row=5, column=0, columnspan=3, pady=20)
        
        self.master.grid_columnconfigure(1, weight=1)

    def browse_input_file(self):
        filename = filedialog.askopenfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if filename:
            self.input_file_path.set(filename)

    def browse_output_file(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".mp3",
            filetypes=[("MP3 files", "*.mp3")],
            initialfile="gre_study_audio.mp3"
        )
        if filename:
            self.output_file_path.set(filename)

    def start_synthesis_thread(self):
        self.start_button.state(['disabled'])
        self.status_text.set("正在初始化...")
        
        synthesis_thread = threading.Thread(target=self.synthesize_and_export)
        synthesis_thread.start()

    def synthesize_and_export(self):
        if not ensure_ffmpeg_is_available(self):
            self.reset_gui_state()
            return
            
        input_file = self.input_file_path.get()
        output_file = self.output_file_path.get()
        
        if not os.path.exists(input_file):
            messagebox.showerror("错误", f"输入文件未找到: {input_file}")
            self.reset_gui_state()
            return
        
        try:
            pause_reflection = int(self.reflection_pause.get())
            pause_separator = int(self.separator_pause.get())
        except ValueError:
            messagebox.showerror("错误", "停顿时间必须是整数 (毫秒)。")
            self.reset_gui_state()
            return

        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                content = f.read()
                paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]
            
            if not paragraphs:
                messagebox.showinfo("完成", "输入文件为空，未生成音频。")
                self.reset_gui_state()
                return
            
            combined_audio = AudioSegment.empty()
            total_paragraphs = len(paragraphs)
            
            self.status_text.set(f"找到 {total_paragraphs} 个段落，开始合成...")

            for i, paragraph in enumerate(paragraphs):
                lang = detect_language(paragraph)
                
                self.status_text.set(f"({i+1}/{total_paragraphs}) 正在合成: {paragraph[:30]}...")
                self.master.update()
                
                audio_segment = synthesize_text(paragraph, lang)
                combined_audio += audio_segment
                
                if lang == "zh":
                    combined_audio += AudioSegment.silent(duration=pause_reflection)
                else:
                    combined_audio += AudioSegment.silent(duration=pause_separator)
                    
            if combined_audio.duration_seconds > 0:
                combined_audio.export(output_file, format="mp3")
                self.status_text.set(f"✅ 合成成功！文件已保存: {output_file}")
                messagebox.showinfo("完成", f"音频文件已成功生成！总时长: {combined_audio.duration_seconds:.2f} 秒")
            else:
                self.status_text.set("❌ 错误：未生成音频内容。")

        except Exception as e:
            error_message = f"合成失败！请检查您的 Google Cloud 认证和设置。\n错误详情: {e}"
            self.status_text.set("❌ 合成失败！")
            messagebox.showerror("合成错误", error_message)
            
        finally:
            self.reset_gui_state()

    def reset_gui_state(self):
        self.start_button.state(['!disabled'])

if __name__ == "__main__":
    root = tk.Tk()
    try:
        app = AudioGeneratorApp(root)
        root.mainloop()
    except Exception as e:
        print(f"致命错误：无法启动 GUI 或 TTS 客户端初始化失败。")
        print(f"错误详情: {e}")