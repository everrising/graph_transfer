import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any

from full_body_detector import validate_full_body_image
from size_analyzer import analyze_clothing_size
from tryon_generator import generate_virtual_tryon
from config import config


def print_header():
    print("=" * 70)
    print("""
   _____   _____  _    _  _   _  _____     _    _  _______ 
  |  __ \ |_   _|| |  | || \ | ||_   _|   | |  | ||__   __|
  | |__) |  | |  | |  | ||  \| |  | |     | |  | |   | |   
  |  _  /   | |  | |  | || . ` |  | |     | |  | |   | |   
  | | \ \  _| |_ | |__| || |\  | _| |_    | |__| |   | |   
  |_|  \_\|_____| \____/ |_| \_||_____|    \____/    |_|   
    """)
    print("=" * 70)
    print("                    AI 虚拟试穿系统 - 命令行版本")
    print("=" * 70)
    print()


def print_menu():
    print("\n" + "=" * 70)
    print("📍 主菜单")
    print("=" * 70)
    print("  1. 全身照检测")
    print("  2. AI 尺码分析")
    print("  3. 虚拟试穿")
    print("  4. 完整流程（检测 → 分析 → 试穿）")
    print("  5. 查看配置信息")
    print("  0. 退出程序")
    print("=" * 70)


def get_image_path() -> Optional[str]:
    print("\n📸 请输入照片路径：")
    print("   例如：C:\\Users\\Name\\Pictures\\photo.jpg 或 ./my_photo.jpg")
    
    image_path = input("\n📁 照片路径: ").strip()
    
    if not image_path:
        print("❌ 路径不能为空！")
        return None
    
    image_path = image_path.strip('"\'')
    path = Path(image_path)
    
    if not path.exists():
        print(f"❌ 文件不存在：{image_path}")
        return None
    
    if path.suffix.lower() not in ['.jpg', '.jpeg', '.png', '.webp', '.bmp']:
        print(f"❌ 不支持的文件格式：{path.suffix}")
        print("   支持的格式：.jpg, .jpeg, .png, .webp, .bmp")
        return None
    
    return str(path)


def get_user_info() -> Dict[str, Any]:
    print("\nℹ️  您可以选择提供以下信息（可选，帮助更准确分析）：")
    
    user_info = {}
    
    print("\n   1. 性别 (男/女/直接回车跳过): ", end="")
    gender = input().strip()
    if gender in ['男', '女']:
        user_info['gender'] = gender
    
    print("   2. 身高 (cm，直接回车跳过): ", end="")
    height = input().strip()
    if height:
        try:
            h = float(height)
            if 100 < h < 250:
                user_info['height'] = h
            else:
                print("   ⚠️  身高值超出正常范围，已跳过")
        except ValueError:
            print("   ⚠️  无效的身高值，已跳过")
    
    print("   3. 体重 (kg，直接回车跳过): ", end="")
    weight = input().strip()
    if weight:
        try:
            w = float(weight)
            if 20 < w < 200:
                user_info['weight'] = w
            else:
                print("   ⚠️  体重值超出正常范围，已跳过")
        except ValueError:
            print("   ⚠️  无效的体重值，已跳过")
    
    print("   4. 年龄 (直接回车跳过): ", end="")
    age = input().strip()
    if age:
        try:
            a = int(age)
            if 0 < a < 120:
                user_info['age'] = a
            else:
                print("   ⚠️  年龄值超出正常范围，已跳过")
        except ValueError:
            print("   ⚠️  无效的年龄值，已跳过")
    
    return user_info


def action_detect():
    print("\n" + "=" * 70)
    print("🔍 步骤 1：全身照检测")
    print("=" * 70)
    
    image_path = get_image_path()
    if not image_path:
        return None
    
    print(f"\n📷 正在分析照片：{image_path}")
    print("   请稍候...\n")
    
    is_full_body, message, details = validate_full_body_image(image_path)
    
    print("=" * 70)
    print("📊 检测结果")
    print("=" * 70)
    print(f"\n{message}")
    print()
    
    if is_full_body:
        return image_path
    else:
        print("❌ 请重新上传包含从头到脚完整身体的照片")
        return None


def action_size_analysis(image_path: Optional[str] = None):
    print("\n" + "=" * 70)
    print("📏 步骤 2：AI 尺码分析")
    print("=" * 70)
    
    if not image_path:
        image_path = get_image_path()
        if not image_path:
            return
    
    user_info = get_user_info()
    
    print(f"\n🧠 正在分析尺码...")
    print("   请稍候，这可能需要几秒钟...\n")
    
    try:
        result, formatted = analyze_clothing_size(image_path, user_info)
        print(formatted)
        
        if result.get("success"):
            print("\n✅ 分析完成！")
            return result
        else:
            print("\n❌ 分析失败")
            return None
            
    except Exception as e:
        print(f"\n❌ 分析过程中出现错误：{e}")
        return None


def action_tryon(image_path: Optional[str] = None):
    print("\n" + "=" * 70)
    print("👕 步骤 3：虚拟试穿")
    print("=" * 70)
    
    if not image_path:
        image_path = get_image_path()
        if not image_path:
            return
    
    print("\n📝 请输入衣服描述或电商链接：")
    print("   例如：")
    print("   - 文字描述：一件蓝色休闲衬衫")
    print("   - 文字描述：黑色修身西装")
    print("   - 电商链接：https://item.taobao.com/...\n")
    
    clothing_input = input("👔 衣服描述或链接: ").strip()
    
    if not clothing_input:
        print("❌ 输入不能为空！")
        return
    
    print(f"\n✨ 正在生成虚拟试穿效果...")
    print("   请稍候，这可能需要几秒钟...\n")
    
    try:
        result, formatted, clothing_info = generate_virtual_tryon(
            person_image_path=image_path,
            clothing_input=clothing_input,
            size_analysis=None
        )
        
        print(formatted)
        
        if result.get("success"):
            print("\n✅ 虚拟试穿完成！")
        else:
            print("\n❌ 虚拟试穿失败")
            
    except Exception as e:
        print(f"\n❌ 虚拟试穿过程中出现错误：{e}")


def action_full_flow():
    print("\n" + "=" * 70)
    print("🚀 完整流程：检测 → 分析 → 试穿")
    print("=" * 70)
    
    print("\n📢 即将开始完整流程，请准备好：")
    print("   1. 一张清晰的全身照")
    print("   2. （可选）补充信息（性别、身高、体重、年龄）")
    print("   3. 想试穿的衣服描述或电商链接\n")
    
    input("按回车键继续...")
    
    image_path = action_detect()
    if not image_path:
        return
    
    print("\n" + "-" * 70)
    input("\n✅ 检测通过！按回车键继续进行尺码分析...")
    
    size_result = action_size_analysis(image_path)
    
    print("\n" + "-" * 70)
    input("\n按回车键继续进行虚拟试穿...")
    
    action_tryon(image_path)


def action_show_config():
    print("\n" + "=" * 70)
    print("⚙️  系统配置信息")
    print("=" * 70)
    
    print(f"\n📌 默认模型提供商：{config.DEFAULT_MODEL_PROVIDER}")
    print(f"📂 输出目录：{config.OUTPUT_DIR}")
    print(f"📂 临时目录：{config.TEMP_DIR}")
    print(f"📏 全身照检测阈值：{config.FULL_BODY_THRESHOLD}")
    print(f"📷 允许的图片格式：{', '.join(config.ALLOWED_IMAGE_FORMATS)}")
    
    print("\n" + "=" * 70)
    print("🔑 API 密钥配置状态")
    print("=" * 70)
    
    if config.QWEN_API_KEY:
        print(f"✅ 通义千问 API 密钥：已配置")
    else:
        print(f"❌ 通义千问 API 密钥：未配置")
    
    if config.WENXIN_API_KEY and config.WENXIN_SECRET_KEY:
        print(f"✅ 文心一言 API 密钥：已配置")
    else:
        print(f"❌ 文心一言 API 密钥：未配置")
    
    if config.XINGHUO_API_KEY and config.XINGHUO_APP_ID and config.XINGHUO_API_SECRET:
        print(f"✅ 星火大模型 API 密钥：已配置")
    else:
        print(f"❌ 星火大模型 API 密钥：未配置")
    
    if config.ZHIPU_API_KEY:
        print(f"✅ 智谱 AI API 密钥：已配置")
    else:
        print(f"❌ 智谱 AI API 密钥：未配置")
    
    print("\n" + "=" * 70)
    print("💡 配置说明")
    print("=" * 70)
    print("\n   请在项目根目录创建 .env 文件，并按照 .env.example 配置 API 密钥。")
    print("   推荐使用通义千问，因为它对视觉分析支持最好。")
    print()
    print("   获取 API 密钥：")
    print("   - 通义千问：https://dashscope.console.aliyun.com/")
    print("   - 智谱 AI：https://open.bigmodel.cn/")
    print("   - 文心一言：https://console.bce.baidu.com/")
    print("   - 星火大模型：https://www.xfyun.cn/")
    print()


def main():
    print_header()
    
    print("📋 快速指南：")
    print("   1. 确保已配置 API 密钥（查看 .env.example）")
    print("   2. 准备一张清晰的全身照")
    print("   3. 选择菜单中的选项开始使用\n")
    
    while True:
        print_menu()
        
        choice = input("\n🎯 请选择操作 (0-5): ").strip()
        
        if choice == '0':
            print("\n👋 感谢使用 AI 虚拟试穿系统！")
            print("   再见！\n")
            sys.exit(0)
        
        elif choice == '1':
            action_detect()
        
        elif choice == '2':
            action_size_analysis()
        
        elif choice == '3':
            action_tryon()
        
        elif choice == '4':
            action_full_flow()
        
        elif choice == '5':
            action_show_config()
        
        else:
            print("\n❌ 无效的选择，请输入 0-5 之间的数字。")
        
        if choice != '0':
            input("\n按回车键返回主菜单...")


if __name__ == "__main__":
    main()
