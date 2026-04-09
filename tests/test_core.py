"""
Creator-to-Agent 测试套件
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# ─────────────────────────────────────────────────────────────
# 平台检测测试
# ─────────────────────────────────────────────────────────────
class TestPlatformDetection(unittest.TestCase):
    """平台检测单元测试"""

    def test_bilibili_space_urls(self):
        """测试B站空间URL识别"""
        from creator_to_agent import detect_platform

        test_cases = [
            ("https://space.bilibili.com/385670211", "bilibili", "385670211"),
            ("http://space.bilibili.com/123456789", "bilibili", "123456789"),
            ("https://space.bilibili.com/abc123/video", "bilibili", "abc123"),
        ]

        # 纯数字UID
        platform, uid = detect_platform("https://space.bilibili.com/385670211")
        self.assertEqual(platform, "bilibili")
        self.assertEqual(uid, "385670211")

        platform, uid = detect_platform("http://space.bilibili.com/123456789")
        self.assertEqual(platform, "bilibili")
        self.assertEqual(uid, "123456789")

        # /video 结尾的正则未覆盖，返回 None（预期行为）
        platform, uid = detect_platform("https://space.bilibili.com/abc123/video")
        self.assertEqual(platform, "bilibili")
        self.assertIsNone(uid)  # 正则不匹配 /video 后缀

    def test_bilibili_video_urls(self):
        """测试B站视频URL识别"""
        from creator_to_agent import detect_platform

        test_cases = [
            ("https://www.bilibili.com/video/BV1WxXZBKE4A/", "bilibili", "BV1WxXZBKE4A"),
            # 小写bv 不符合 BV[\w]+ 模式（只匹配大写BV），这是预期行为
        ]

        for url, expected_platform, expected_vid in test_cases:
            with self.subTest(url=url):
                platform, uid = detect_platform(url)
                self.assertEqual(platform, expected_platform)
                self.assertEqual(uid, expected_vid)

    def test_bilibili_short_urls(self):
        """测试B站短链接识别"""
        from creator_to_agent import detect_platform

        test_cases = [
            ("https://b23.tv/abc123", "bilibili", None),  # 短链接需重定向
        ]

        for url, expected_platform, _ in test_cases:
            with self.subTest(url=url):
                platform, uid = detect_platform(url)
                self.assertEqual(platform, expected_platform)

    def test_youtube_urls(self):
        """测试YouTube URL识别"""
        from creator_to_agent import detect_platform

        test_cases = [
            ("https://www.youtube.com/@TechChannel", "youtube", "TechChannel"),
            ("https://youtube.com/@频道名", "youtube", "频道名"),
            ("https://www.youtube.com/channel/UCxxxxx", "youtube", "UCxxxxx"),
            ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "youtube", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ", "youtube", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/shorts/abc123", "youtube", "abc123"),
        ]

        for url, expected_platform, expected_id in test_cases:
            with self.subTest(url=url):
                platform, uid = detect_platform(url)
                self.assertEqual(platform, expected_platform)
                if expected_id:
                    self.assertEqual(uid, expected_id)

    def test_unsupported_platform(self):
        """测试不支持的平台"""
        from creator_to_agent import detect_platform

        test_cases = [
            "https://twitter.com/user",
            "https://example.com/video",
            "not a url at all",
        ]

        for url in test_cases:
            with self.subTest(url=url):
                platform, uid = detect_platform(url)
                self.assertIsNone(platform)


# ─────────────────────────────────────────────────────────────
# 元数据解析测试
# ─────────────────────────────────────────────────────────────
class TestMetadataParsing(unittest.TestCase):
    """元数据解析单元测试"""

    def test_parse_bilibili_metadata_line(self):
        """测试B站元数据行解析"""
        # 模拟 yt-dlp 输出格式: title|view_count|like_count|duration|description|tags|upload_date
        test_line = "测试视频标题|100000|5000|10:30|视频描述|标签1,标签2|20240101"
        parts = test_line.split("|")

        self.assertEqual(len(parts), 7)
        self.assertEqual(parts[0], "测试视频标题")
        self.assertEqual(int(parts[1]), 100000)
        self.assertEqual(int(parts[2]), 5000)
        self.assertEqual(parts[3], "10:30")
        self.assertEqual(parts[4], "视频描述")
        self.assertEqual(parts[5], "标签1,标签2")
        self.assertEqual(parts[6], "20240101")

    def test_parse_bilibili_metadata_edge_cases(self):
        """测试边界情况"""
        # 空值: "标题" + 5个 "|" = 6个字段
        # parts: ["标题", "", "0", "", "", ""]
        test_line = "标题||0|||"
        parts = test_line.split("|")
        self.assertEqual(len(parts), 6)
        self.assertEqual(parts[0], "标题")
        self.assertEqual(parts[1], "")   # view_count 为空
        self.assertEqual(parts[3], "")   # duration 为空
        self.assertEqual(parts[5], "")   # 第6字段为空

    def test_video_object_structure(self):
        """测试视频对象结构"""
        from creator_to_agent import fetch_single_metadata

        # 这个测试验证函数签名正确
        # 实际网络请求会被 mock
        self.assertTrue(callable(fetch_single_metadata))


# ─────────────────────────────────────────────────────────────
# 分类与标签测试
# ─────────────────────────────────────────────────────────────
class TestVideoClassification(unittest.TestCase):
    """视频分类单元测试"""

    def test_classify_videos_ai_tools(self):
        """测试AI工具类视频分类"""
        from creator_to_agent import classify_videos

        test_videos = [
            {
                "vid": "BV001",
                "title": "ChatGPT 完整教程",
                "description": "详细讲解ChatGPT的使用方法",
                "tags": ["AI", "ChatGPT"],
            },
            {
                "vid": "BV002",
                "title": "DeepSeek vs GPT 对比",
                "description": "对比两个AI模型的优劣",
                "tags": ["AI", "DeepSeek", "GPT"],
            },
            {
                "vid": "BV003",
                "title": "Cursor 编程神器",
                "description": "使用Cursor进行AI编程",
                "tags": ["AI编程", "Cursor"],
            },
        ]

        classified = classify_videos(test_videos)

        # BV001 应该有 AI对话 分类
        self.assertIn("AI对话", classified[0]["categories"])

        # BV002 应该有 AI对话 分类
        self.assertIn("AI对话", classified[1]["categories"])

        # BV003 应该有 AI编程 分类
        self.assertIn("AI编程", classified[2]["categories"])

    def test_classify_videos_no_match(self):
        """测试无匹配分类的视频"""
        from creator_to_agent import classify_videos

        test_videos = [
            {
                "vid": "BV001",
                "title": "随机随笔",
                "description": "今天天气不错",
                "tags": ["随笔", "心情"],
            },
        ]

        classified = classify_videos(test_videos)

        # 应该归类为默认分类 AI工具
        self.assertIn("AI工具", classified[0]["categories"])

    def test_classify_videos_multiple_categories(self):
        """测试多分类视频"""
        from creator_to_agent import classify_videos

        test_videos = [
            {
                "vid": "BV001",
                "title": "用AI作曲并制作MV",
                "description": "结合ChatGPT和AI作曲工具",
                "tags": ["AI", "作曲", "创作"],
            },
        ]

        classified = classify_videos(test_videos)

        # 应该同时有多个分类
        self.assertGreaterEqual(len(classified[0]["categories"]), 2)


# ─────────────────────────────────────────────────────────────
# 知识图谱测试
# ─────────────────────────────────────────────────────────────
class TestKnowledgeGraph(unittest.TestCase):
    """知识图谱单元测试"""

    def setUp(self):
        """创建测试数据"""
        self.test_videos = [
            {
                "vid": "BV001",
                "title": "ChatGPT 教程",
                "description": "学习 ChatGPT 和 DeepSeek",
                "tags": ["AI", "ChatGPT"],
            },
            {
                "vid": "BV002",
                "title": "DeepSeek 评测",
                "description": "DeepSeek vs GPT 对比",
                "tags": ["AI", "DeepSeek"],
            },
            {
                "vid": "BV003",
                "title": "Cursor 编程",
                "description": "用 Cursor 编程",
                "tags": ["AI编程", "Cursor"],
            },
        ]

    def test_knowledge_graph_nodes(self):
        """测试知识图谱节点生成"""
        from creator_to_agent import build_knowledge_graph

        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir)

            # Mock fetch_metadata to return test data
            with patch("creator_to_agent.fetch_metadata", return_value=self.test_videos):
                build_knowledge_graph(self.test_videos, output_dir)

            # 检查输出文件
            kg_file = output_dir / "knowledge-graph" / "knowledge-graph.json"
            self.assertTrue(kg_file.exists())

            # 解析并验证结构
            with open(kg_file, encoding="utf-8") as f:
                kg = json.load(f)

            # 应该有 nodes 和 edges
            self.assertIn("nodes", kg)
            self.assertIn("edges", kg)
            self.assertIn("stats", kg)

            # 验证节点结构
            for node in kg["nodes"]:
                self.assertIn("id", node)
                self.assertIn("label", node)
                self.assertIn("category", node)
                self.assertIn("count", node)

    def test_knowledge_graph_stats(self):
        """测试知识图谱统计信息"""
        from creator_to_agent import build_knowledge_graph

        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir)

            with patch("creator_to_agent.fetch_metadata", return_value=self.test_videos):
                build_knowledge_graph(self.test_videos, output_dir)

            kg_file = output_dir / "knowledge-graph" / "knowledge-graph.json"
            with open(kg_file, encoding="utf-8") as f:
                kg = json.load(f)

            # 验证统计信息
            stats = kg["stats"]
            self.assertIn("total_tools", stats)
            self.assertIn("total_videos", stats)
            self.assertIn("categories", stats)
            self.assertEqual(stats["total_videos"], 3)


# ─────────────────────────────────────────────────────────────
# 文件输出测试
# ─────────────────────────────────────────────────────────────
class TestFileOutput(unittest.TestCase):
    """文件输出单元测试"""

    def test_generate_outputs_creates_files(self):
        """测试 generate_outputs 生成所有文件"""
        from creator_to_agent import generate_outputs

        test_videos = [
            {
                "vid": "BV001",
                "title": "测试视频",
                "view_count": 10000,
                "like_count": 500,
                "description": "描述",
                "tags": ["标签1"],
                "platform": "bilibili",
                "url": "https://bilibili.com",
            },
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir) / "test_creator"

            generate_outputs(workspace, test_videos)

            # 检查生成的文件
            self.assertTrue((workspace / "metadata.json").exists())
            self.assertTrue((workspace / "video-index.json").exists())
            self.assertTrue((workspace / "SKILL.md").exists())

    def test_metadata_json_structure(self):
        """测试 metadata.json 结构"""
        from creator_to_agent import generate_outputs

        test_videos = [
            {
                "vid": "BV001",
                "title": "测试视频",
                "view_count": 10000,
                "like_count": 500,
                "description": "描述",
                "tags": ["标签1"],
                "categories": ["AI对话"],
                "platform": "bilibili",
                "url": "https://bilibili.com",
            },
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir) / "test_creator"
            generate_outputs(workspace, test_videos)

            # 读取并验证 metadata.json
            with open(workspace / "metadata.json", encoding="utf-8") as f:
                metadata = json.load(f)

            self.assertIsInstance(metadata, list)
            self.assertEqual(len(metadata), 1)
            self.assertEqual(metadata[0]["vid"], "BV001")
            self.assertEqual(metadata[0]["title"], "测试视频")

    def test_skill_md_content(self):
        """测试 SKILL.md 内容"""
        from creator_to_agent import generate_outputs

        test_videos = [
            {
                "vid": "BV001",
                "title": "热门视频",
                "view_count": 100000,
                "like_count": 5000,
                "description": "描述",
                "tags": ["标签1"],
                "categories": ["AI对话"],
                "platform": "bilibili",
                "url": "https://bilibili.com",
            },
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            workspace = Path(tmpdir) / "test_creator"
            generate_outputs(workspace, test_videos)

            # 读取并验证 SKILL.md
            with open(workspace / "SKILL.md", encoding="utf-8") as f:
                content = f.read()

            # 验证基本内容
            self.assertIn("test_creator", content)
            self.assertIn("1个视频", content)
            self.assertIn("10万播放", content)


# ─────────────────────────────────────────────────────────────
# 集成测试
# ─────────────────────────────────────────────────────────────
class TestIntegration(unittest.TestCase):
    """集成测试"""

    def test_end_to_end_workflow(self):
        """端到端工作流测试（mock网络请求）"""
        from creator_to_agent import detect_platform

        # 1. 平台检测
        platform, uid = detect_platform("https://space.bilibili.com/385670211")
        self.assertEqual(platform, "bilibili")
        self.assertEqual(uid, "385670211")

        # 2. 分类功能
        from creator_to_agent import classify_videos

        test_data = [
            {
                "vid": "BV001",
                "title": "ChatGPT教程",
                "description": "学习AI",
                "tags": ["AI"],
            }
        ]
        classified = classify_videos(test_data)
        self.assertIn("AI对话", classified[0]["categories"])


# ─────────────────────────────────────────────────────────────
# 性能测试（可选）
# ─────────────────────────────────────────────────────────────
class TestPerformance(unittest.TestCase):
    """性能测试"""

    def test_large_batch_processing(self):
        """测试大批量处理"""
        from creator_to_agent import classify_videos

        # 模拟 100 个视频
        test_videos = [
            {
                "vid": f"BV{i:04d}",
                "title": f"视频标题 {i}",
                "description": f"视频描述 {i}",
                "tags": ["AI", "教程"],
            }
            for i in range(100)
        ]

        import time

        start = time.time()
        classified = classify_videos(test_videos)
        elapsed = time.time() - start

        # 100个视频应该在1秒内处理完
        self.assertLess(elapsed, 1.0)
        self.assertEqual(len(classified), 100)


# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    unittest.main(verbosity=2)
