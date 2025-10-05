import os
from google.cloud import texttospeech

# 确保您已通过 'gcloud auth application-default login' 完成身份验证

def convert_txt_to_mp3(input_filename, output_filename, text_to_speak):
    """
    将文本内容合成为高质量的 MP3 音频文件。
    """
    # 实例化一个客户端
    client = texttospeech.TextToSpeechClient()

    # 1. 设置输入文本
    # 我们使用 'text' 属性来输入纯文本
    synthesis_input = texttospeech.SynthesisInput(text=text_to_speak)

    # 2. 设置语音配置（选择地道的英式英语 WaveNet 语音）
    # WaveNet 语音是 Google 的高质量、听起来最自然的语音。
    # 'en-GB-Wavenet-F' 是一个非常地道的英式女声，您也可以尝试其他字母（如 D, E）。
    voice = texttospeech.VoiceSelectionParams(
        language_code="en-GB",
        name="en-GB-Wavenet-F"  
    )

    # 3. 设置音频配置（输出格式为 MP3）
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3
    )

    # 4. 调用 API 进行合成
    response = client.synthesize_speech(
        input=synthesis_input, voice=voice, audio_config=audio_config
    )

    # 5. 将二进制音频内容写入 MP3 文件
    with open(output_filename, "wb") as out:
        out.write(response.audio_content)
        print(f'音频内容已保存到文件: {output_filename}')

# --- 使用示例 ---
if __name__ == "__main__":
    # A. 准备您的输入 TXT 文件
    INPUT_FILE = "gre_daily_review.txt"
    OUTPUT_FILE = "gre_review_audio.mp3"

    # 确保 TXT 文件存在，并读取其内容
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            text_content = f.read()
    except FileNotFoundError:
        print(f"错误：未找到文件 {INPUT_FILE}。请创建此文件并放入您的英文内容。")
        exit()
    
    # B. 运行转换函数
    if text_content.strip():
        print(f"正在转换文件 '{INPUT_FILE}' ({len(text_content.split())} 词)...")
        convert_txt_to_mp3(INPUT_FILE, OUTPUT_FILE, text_content)
    else:
        print(f"文件 {INPUT_FILE} 为空，无需转换。")