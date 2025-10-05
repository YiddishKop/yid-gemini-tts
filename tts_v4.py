import os
import re
import io
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from google.cloud import texttospeech
from pydub import AudioSegment

# ====================
# 配置部分 (TTS 客户端和语音配置)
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

# ====================
# 核心功能：文本处理与 API 调用
# ====================

def detect_language(text):
    """
    通过检查文本中是否包含中文字符来判断主要语言。
    """
    chinese_count = len(re.findall(r'[\u4e00-\u9fff]', text))
    total_chars = len(text)
    
    # 阈值设置为 15%
    if total_chars > 0 and chinese_count / total_chars > 0.15:
        return "zh"
    return "en"


def synthesize_text(text, lang_code):
    """
    调用 Google Cloud Text-to-Speech API 生成音频。
    """
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    if lang_code == "zh":
        voice = CHINESE_VOICE
        audio_config = CHINESE_AUDIO_CONFIG
    else:
        voice = ENGLISH_VOICE
        audio_config = ENGLISH_AUDIO_CONFIG

    # 调用 TTS API
    response = tts_client.synthesize_speech(
        input=synthesis_input, voice=voice, audio_config=audio_config
    )
    
    return AudioSegment.from_file(io.BytesIO(response.audio_content), format="mp3")


# ====================
# GUI 类
# ====================

class AudioGeneratorApp:
    def __init__(self, master):
        self.master = master
        master.title("GRE 词汇音频生成器")

        # 字体样式
        style = ttk.Style()
        style.configure('TButton', font=('Helvetica', 10), padding=5)
        style.configure('TLabel', font=('Helvetica', 10), padding=5)

        # 变量存储文件路径和参数
        self.input_file_path = tk.StringVar(value="请选择输入文本文件 (如: gre_mixed_content.txt)")
        self.output_file_path = tk.StringVar(value="请选择输出音频文件 (如: gre_study_audio.mp3)")
        self.reflection_pause = tk.StringVar(value="3000")
        self.separator_pause = tk.StringVar(value="500")
        self.status_text = tk.StringVar(value="等待开始...")

        # 创建并放置控件
        self.create_widgets()

    def create_widgets(self):
        # --- 输入文件选择 ---
        ttk.Label(self.master, text="输入文件路径:").grid(row=0, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.input_file_path, width=50, state='readonly').grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(self.master, text="浏览...", command=self.browse_input_file).grid(row=0, column=2, padx=5, pady=5)

        # --- 输出文件选择 ---
        ttk.Label(self.master, text="输出文件路径:").grid(row=1, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.output_file_path, width=50, state='readonly').grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(self.master, text="浏览...", command=self.browse_output_file).grid(row=1, column=2, padx=5, pady=5)

        # --- 停顿时间设置 ---
        ttk.Label(self.master, text="中文后思考时间 (ms):").grid(row=2, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.reflection_pause, width=15).grid(row=2, column=1, sticky="w", padx=5, pady=5)

        ttk.Label(self.master, text="段落分隔时间 (ms):").grid(row=3, column=0, sticky="w")
        ttk.Entry(self.master, textvariable=self.separator_pause, width=15).grid(row=3, column=1, sticky="w", padx=5, pady=5)

        # --- 状态显示 ---
        ttk.Label(self.master, text="状态:").grid(row=4, column=0, sticky="w")
        ttk.Label(self.master, textvariable=self.status_text, foreground="blue").grid(row=4, column=1, sticky="w", padx=5, pady=10)

        # --- 开始按钮 ---
        self.start_button = ttk.Button(self.master, text="🚀 开始生成音频", command=self.start_synthesis_thread)
        self.start_button.grid(row=5, column=0, columnspan=3, pady=20)
        
        # 将网格权重配置应用于列，确保中心列可以扩展
        self.master.grid_columnconfigure(1, weight=1)

    # --- 浏览文件函数 ---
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

    # --- 启动线程 ---
    def start_synthesis_thread(self):
        # 禁用按钮，防止多次点击
        self.start_button.state(['disabled'])
        self.status_text.set("正在初始化...")
        
        # 使用线程运行合成，防止GUI卡死
        synthesis_thread = threading.Thread(target=self.synthesize_and_export)
        synthesis_thread.start()

    # --- 核心合成逻辑 (在线程中运行) ---
    def synthesize_and_export(self):
        input_file = self.input_file_path.get()
        output_file = self.output_file_path.get()
        
        # 验证文件路径
        if not os.path.exists(input_file):
            messagebox.showerror("错误", f"输入文件未找到: {input_file}")
            self.reset_gui_state()
            return
        
        # 尝试获取停顿时间
        try:
            pause_reflection = int(self.reflection_pause.get())
            pause_separator = int(self.separator_pause.get())
        except ValueError:
            messagebox.showerror("错误", "停顿时间必须是整数 (毫秒)。")
            self.reset_gui_state()
            return

        try:
            # 1. 读取并按段落分割文本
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

            # 2. 循环处理每个段落
            for i, paragraph in enumerate(paragraphs):
                lang = detect_language(paragraph)
                
                # 更新状态条
                self.status_text.set(f"({i+1}/{total_paragraphs}) 正在合成: {paragraph[:30]}...")
                self.master.update() # 强制更新 GUI
                
                # 3. 生成音频并合并
                audio_segment = synthesize_text(paragraph, lang)
                combined_audio += audio_segment
                
                # 4. 根据语言插入不同时长的停顿
                if lang == "zh":
                    combined_audio += AudioSegment.silent(duration=pause_reflection)
                else:
                    combined_audio += AudioSegment.silent(duration=pause_separator)
                    
            # 5. 导出最终 MP3 文件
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
        # 重新启用按钮
        self.start_button.state(['!disabled'])

if __name__ == "__main__":
    root = tk.Tk()
    # 防止因缺少依赖导致程序崩溃
    try:
        app = AudioGeneratorApp(root)
        root.mainloop()
    except Exception as e:
        # 在Tkinter初始化失败的情况下，打印错误到控制台
        print(f"致命错误：无法启动 GUI 或 TTS 客户端初始化失败。请检查依赖项。")
        print(f"错误详情: {e}")