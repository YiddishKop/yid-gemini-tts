import os
import re
from google.cloud import texttospeech
from pydub import AudioSegment
import io 

# =========================================================
# 运行前检查 (请确保已完成):
# 1. FFmpeg: 确保 FFmpeg 已安装并配置到系统路径。
# 2. Google Cloud 认证: gcloud auth application-default login
# 3. 输入文件格式: gre_mixed_content.txt 中，只包含需要朗读的文本，中英文段落用【空行】分隔。
# =========================================================

# ====================
# 配置部分 
# ====================

# 纯文本输入文件
INPUT_TXT_FILE = "gre005.txt"

# 最终输出的 MP3 文件
OUTPUT_MP3_FILE = "gre_study_audio.mp3"

# Google Cloud TTS 客户端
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

# 定义思考时间和其他停顿
PAUSE_FOR_REFLECTION_MS = 3000 # 3秒思考时间
PAUSE_SEPARATOR_MS = 500       # 0.5秒段落分隔

# ====================
# 核心功能：文本处理与 API 调用
# ====================

def detect_language(text):
    """
    通过检查文本中是否包含中文字符来判断主要语言，增强对中文的识别。
    """
    chinese_count = len(re.findall(r'[\u4e00-\u9fff]', text))
    total_chars = len(text)
    
    # 阈值设置为 15%
    if total_chars > 0 and chinese_count / total_chars > 0.15:
        return "zh"
    return "en"


def synthesize_text(text, lang_code):
    """
    调用 Google Cloud Text-to-Speech API 生成音频，并打印详细信息。
    """
    
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    # --- 调试日志打印 ---
    print("--------------------------------------------------")
    if lang_code == "zh":
        voice = CHINESE_VOICE
        audio_config = CHINESE_AUDIO_CONFIG
        print(f"✅ DETECTED: ZH (Chinese Voice - {CHINESE_VOICE.name})")
    else:
        voice = ENGLISH_VOICE
        audio_config = ENGLISH_AUDIO_CONFIG
        print(f"🟢 DETECTED: EN (English Voice - {ENGLISH_VOICE.name})")
    
    print(f"-> TEXT: {text.strip()}")
    print("--------------------------------------------------")
    # --- 调试日志打印 ---

    # 调用 TTS API
    response = tts_client.synthesize_speech(
        input=synthesis_input, voice=voice, audio_config=audio_config
    )
    
    return AudioSegment.from_file(io.BytesIO(response.audio_content), format="mp3")


def main():
    """
    主函数：读取文件，处理段落，合并音频。
    """
    if not os.path.exists(INPUT_TXT_FILE):
        print(f"Error: Input file '{INPUT_TXT_FILE}' not found.")
        print("Please create the file and add your mixed text, using an empty line to separate Chinese and English paragraphs.")
        return

    # 1. 读取并按段落分割文本
    with open(INPUT_TXT_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

    if not paragraphs:
        print("Error: Input file is empty.")
        return
        
    combined_audio = AudioSegment.empty()

    print(f"Found {len(paragraphs)} paragraphs to process...")
    print("Starting synthesis (Check the logs above to confirm language detection is correct for each block):")

    # 2. 循环处理每个段落
    for paragraph in paragraphs:
        lang = detect_language(paragraph)
        
        # 3. 生成音频并合并
        try:
            audio_segment = synthesize_text(paragraph, lang)
            
            # 合并音频片段
            combined_audio += audio_segment
            
            # 4. 根据语言插入不同时长的停顿
            if lang == "zh":
                # 在中文后插入 3 秒思考时间
                combined_audio += AudioSegment.silent(duration=PAUSE_FOR_REFLECTION_MS)
            else:
                # 在英文后插入 0.5 秒分隔
                combined_audio += AudioSegment.silent(duration=PAUSE_SEPARATOR_MS)
                
        except Exception as e:
            # 捕获异常
            if '400' in str(e) or '403' in str(e):
                print(f"\n!!! Synthesis FAILED DUE TO API ERROR !!!")
                print(f"The API returned an error. Please check your Google Cloud project's billing and API enablement.")
            
            print(f"Error details: {e}\n")
            continue

    # 5. 导出最终 MP3 文件
    print("\n--- Audio Synthesis Complete ---")
    if combined_audio.duration_seconds > 0:
        combined_audio.export(OUTPUT_MP3_FILE, format="mp3")
        print(f"Successfully created final audio file: {OUTPUT_MP3_FILE}")
        print(f"Total duration: {combined_audio.duration_seconds:.2f} seconds")
    else:
        print("No audio content was successfully generated. Check the logs above for specific synthesis failures.")


if __name__ == "__main__":
    print("Starting GRE Audio Generation...")
    main()