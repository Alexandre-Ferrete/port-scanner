import unittest

from src.target import target

class TestTarget (unittest.TestCase):

    def test_localhostIP (self):
        self.assertEqual(True, target("127.0.0.1"))

    def test_otherIP (self):
        self.assertEqual(False, target("8.8.8.8"))

    def test_Ip1 (self):
        self.assertEqual(True, target("127.5.5.5"))

    def test_Ip2 (self):
        self.assertEqual(True, target("10.255.255.1"))

    def test_Ip3 (self):
        self.assertEqual(True, target("172.16.0.1"))

    def test_Ip4(self):
        self.assertEqual(True, target("172.31.255.255"))

    def test_Ip5(self):
            self.assertEqual(True, target("192.168.1.10"))

    def test_Ip6(self):
            self.assertEqual(False, target("172.15.0.15"))

    def test_Ip7(self):
            self.assertEqual(False, target("11.0.0.1"))

        
        