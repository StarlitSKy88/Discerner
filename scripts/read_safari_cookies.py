#!/usr/bin/env python3
"""
读取 Safari 的 B站 Cookie（SESSDATA 和其他关键字段）
macOS Safari Cookie 存储在 ~/Library/Cookies/Cookies.binarycookies
"""
import struct
import os
import sys
import zlib

COOKIE_DB = os.path.expanduser("~/Library/Cookies/Cookies.binarycookies")

def read_binary_cookies(path):
    """解析 Safari Cookies.binarycookies 文件"""
    cookies = {}
    if not os.path.exists(path):
        print(f"❌ 文件不存在: {path}", file=sys.stderr)
        print("💡 提示：Safari 可能禁用了 Cookie 存储，请先在 Safari 偏好设置中启用", file=sys.stderr)
        return cookies
    
    with open(path, 'rb') as f:
        data = f.read()
    
    # 解析 binary cookie 格式
    # Header: 4 bytes magic "cook", 4 bytes version, 4 bytes num_pages
    magic = data[:4]
    if magic != b'cook':
        print(f"❌ 不是有效的 Cookies.binarycookies 文件 (magic={magic})", file=sys.stderr)
        return cookies
    
    offset = 8  # skip magic + version
    num_pages = struct.unpack('>I', data[offset:offset+4])[0]
    offset += 4
    
    page_offsets = []
    for _ in range(num_pages):
        page_offsets.append(struct.unpack('>I', data[offset:offset+4])[0])
        offset += 4
    
    for page_offset in page_offsets:
        offset = page_offset
        num_cookies = struct.unpack('>I', data[offset:offset+4])[0]
        offset += 4
        
        # 读取 cookie 偏移量索引
        cookie_offsets = []
        for _ in range(num_cookies):
            cookie_offsets.append(struct.unpack('<I', data[offset:offset+4])[0])
            offset += 4
        
        # 读取每个 cookie
        for co in cookie_offsets:
            try:
                o = page_offset + co
                # flag (1 byte) + name_len (2) + path_len (2) + value_len (2)
                flag = data[o]
                o += 1
                name_len = struct.unpack('>H', data[o:o+2])[0]; o += 2
                path_len = struct.unpack('>H', data[o:o+2])[0]; o += 2
                value_len = struct.unpack('>H', data[o:o+2])[0]; o += 2
                
                # domain (1 byte len + data) + name + path + value
                domain_len = data[o]; o += 1
                domain = data[o:o+domain_len].decode('utf-8', errors='ignore'); o += domain_len
                
                name = data[o:o+name_len].decode('utf-8', errors='ignore'); o += name_len
                path = data[o:o+path_len].decode('utf-8', errors='ignore'); o += path_len
                value = data[o:o+value_len].decode('utf-8', errors='ignore'); o += value_len
                
                # Skip end marker
                
                if 'bilibili' in domain.lower() or 'bilibili' in name.lower():
                    cookies[name] = {
                        'domain': domain,
                        'name': name,
                        'value': value[:100] + ('...' if len(value) > 100 else '')
                    }
            except Exception:
                pass
    
    return cookies


if __name__ == '__main__':
    print(f"🔍 读取 Safari Cookie: {COOKIE_DB}\n")
    cookies = read_binary_cookies(COOKIE_DB)
    
    if not cookies:
        print("❌ 未找到任何 B站相关 Cookie")
        print("\n💡 可能原因：")
        print("   1. Safari 未登录 B站")
        print("   2. Safari 阻止了跨站 Cookie")
        print("   3. 请尝试方式 1（Web 检查器）获取 Cookie")
        sys.exit(1)
    
    print(f"✅ 找到 {len(cookies)} 个 B站相关 Cookie:\n")
    for name, info in cookies.items():
        print(f"  🍪 {name}")
        print(f"     值: {info['value']}")
        print()
    
    print("=" * 60)
    print("📋 完整 Cookie 值（用于 yt-dlp）:")
    full = "; ".join(f"{v['name']}={v['value']}" for v in cookies.values() if v['value'])
    print(full[:500])
    print("=" * 60)
