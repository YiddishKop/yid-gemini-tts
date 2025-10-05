import os
import re
from google.cloud import texttospeech
from pydub import AudioSegment

# ====================
# 配置部分
# ====================

# 纯文本输入文件
INPUT_TXT_FILE = "gretest.txt"

# 最终输出的 MP3 文件
OUTPUT_MP3_FILE = "gre_study_audio.mp3"

# Google Cloud TTS 客户端
tts_client = texttospeech.TextToSpeechClient()

# 英文配置：选择拟人且地道的发音
# 推荐声音：
#   en-US-Standard-C (男声) / en-US-Wavenet-F (女声, 拟人度高)
#   en-US-Wavenet-A (男声, 拟人度高)
# 这里选择一个 Wavenet (拟人化) 女声
ENGLISH_VOICE = texttospeech.VoiceSelectionParams(
    language_code="en-US",
    name="en-US-Neural2-G",  # Wavenet 声音提供最高质量和拟人度
)
ENGLISH_AUDIO_CONFIG = texttospeech.AudioConfig(
    audio_encoding=texttospeech.AudioEncoding.MP3
)

# 中文配置：标准普通话发音
CHINESE_VOICE = texttospeech.VoiceSelectionParams(
    language_code="zh-CN",
    name="zh-CN-Standard-A",
)
CHINESE_AUDIO_CONFIG = texttospeech.AudioConfig(
    audio_encoding=texttospeech.AudioEncoding.MP3
)

# 临时音频片段列表
temp_audio_segments = []

# ====================
# 核心功能：文本处理与 API 调用
# ====================

def detect_language(text):
    """
    通过检查文本中是否包含大量中文字符来判断主要语言。
    """
    # 统计中文字符数量（匹配 Unicode 范围内的 CJK 字符）
    chinese_count = len(re.findall(r'[\u4e00-\u9fff]', text))
    
    # 设定一个阈值（例如，如果超过 25% 的字符是中文，就认为是中文段落）
    if chinese_count / max(1, len(text)) > 0.25:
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
        print(f"-> Processing (ZH): {text[:30]}...")
    else:
        voice = ENGLISH_VOICE
        audio_config = ENGLISH_AUDIO_CONFIG
        print(f"-> Processing (EN): {text[:30]}...")

    response = tts_client.synthesize_speech(
        input=synthesis_input, voice=voice, audio_config=audio_config
    )
    
    # 将原始 MP3 二进制数据转换成 pydub AudioSegment
    return AudioSegment.from_file(io.BytesIO(response.audio_content), format="mp3")


def main():
    """
    主函数：读取文件，处理段落，合并音频。
    """
    if not os.path.exists(INPUT_TXT_FILE):
        print(f"Error: Input file '{INPUT_TXT_FILE}' not found.")
        print("Please create the file and add your mixed text.")
        return

    # 1. 读取并按段落分割文本
    with open(INPUT_TXT_FILE, 'r', encoding='utf-8') as f:
        # 使用空行分割段落，并移除空白行
        content = f.read()
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

    if not paragraphs:
        print("Error: Input file is empty.")
        return
        
    # 初始化最终音频 (pydub 要求从一个空音频开始)
    combined_audio = AudioSegment.empty()

    print(f"Found {len(paragraphs)} paragraphs to process...")

    # 2. 循环处理每个段落
    for paragraph in paragraphs:
        lang = detect_language(paragraph)
        
        # 3. 生成音频并合并
        try:
            audio_segment = synthesize_text(paragraph, lang)
            combined_audio += audio_segment
        except Exception as e:
            print(f"An error occurred while synthesizing text: {e}")
            continue

    # 4. 导出最终 MP3 文件
    print("\n--- Audio Synthesis Complete ---")
    if combined_audio.duration_seconds > 0:
        combined_audio.export(OUTPUT_MP3_FILE, format="mp3")
        print(f"Successfully created final audio file: {OUTPUT_MP3_FILE}")
        print(f"Total duration: {combined_audio.duration_seconds:.2f} seconds")
    else:
        print("No audio content was successfully generated.")

# 导入 io 模块用于处理 API 返回的二进制数据
import io

if __name__ == "__main__":
    # 在运行前，确保 Google Cloud 认证已设置（通常通过 gcloud login）
    # 或者设置环境变量 GOOGLE_APPLICATION_CREDENTIALS
    print("Starting GRE Audio Generation...")
    main()