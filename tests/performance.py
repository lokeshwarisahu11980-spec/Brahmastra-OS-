"""Run with python3 tests/performance.py in a checkout."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'aether-os/shell'))
import performance as p


class Policy(unittest.TestCase):
    def test_matrix(self):
        for cpu, ram, gpu, expected in [
            (2,4096,True,'light'), (8,3900,True,'light'), (2,16000,False,'light'),
            (4,8192,True,'balanced'), (8,16000,False,'balanced'), (8,16000,True,'quality')
        ]:
            for key in ('auto','invalid'):
                self.assertEqual(p.select(key,cpu,ram,gpu),expected)
            for key in ('light','balanced','quality'):
                self.assertEqual(p.select(key,cpu,ram,gpu),key)

    def test_container(self):
        inputs = {'/proc/meminfo':'MemTotal: 16777216 kB',
                  '/sys/fs/cgroup/cpu.max':'200000 100000',
                  '/sys/fs/cgroup/memory.max':'4294967296'}
        with patch.object(p,'read',side_effect=inputs.get), patch.object(p.os,'sched_getaffinity',return_value=set(range(16))):
            p.hardware.cache_clear()
            self.assertEqual(p.hardware()[:2],(2,4096))
            p.hardware.cache_clear()


if __name__ == '__main__':
    unittest.main()
