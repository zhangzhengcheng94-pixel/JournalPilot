"""Regression cases for parallel Chinese/English abstracts."""
import unittest

from manuscript import parse, split


class PairedAbstracts(unittest.TestCase):
    title = "A study of bilingual keyword extraction from large collections"

    def test_mixed_sections(self):
        draft = split(
            self.title + "\n【摘 要】我们提取关键词作为语义特征。\n关键词：文本；特征"
            "\nAbstract: The introduction of a new encoder improved the results."
            "\nKey words: text; feature\n1. Introduction\nDo not include"
        )
        self.assertEqual(draft["title"], self.title)
        self.assertEqual(draft["abstract"], "我们提取关键词作为语义特征。 The introduction of a new encoder improved the results.")
        self.assertEqual(draft["keywords"], "文本；特征; text; feature")

    def test_english_first_and_traditional(self):
        raw = self.title + "\r\nAbstract: We studied keywords in these texts. Keywords: corpus\r\n"
        raw += "【摘要】我們研究了關鍵詞提取。關鍵詞：語料庫\r\n緒論\r\n忽略"
        d = parse(raw.encode("utf-16"), "txt")
        self.assertEqual(d["abstract"], "We studied keywords in these texts. 我們研究了關鍵詞提取。")
        self.assertEqual(d["keywords"], "corpus; 語料庫")

    def test_headings_and_duplicate_terms(self):
        d = split(self.title + "\nAbstract\nWe identify disciplinary terms.\nKeywords\nNLP\n摘要：术语识别。\n关键词：NLP")
        self.assertEqual(d["keywords"], "NLP")
        self.assertIn("术语识别", d["abstract"])

    def test_long_parallel_input(self):
        d = split(self.title + "\n摘要：" + "描述" * 3000 + "\nAbstract: Second language included.")
        self.assertLessEqual(len(d["abstract"]), 5000)
        self.assertTrue(d["abstract"].endswith("Second language included."))

    def test_chinese_prose(self):
        d = split("标题：中文关键词提取的多语种对照研究\n摘要：关键词提取需要分析上下文。我们比较关键词的数量。")
        self.assertEqual(d["keywords"], "")
        self.assertIn("比较关键词", d["abstract"])
