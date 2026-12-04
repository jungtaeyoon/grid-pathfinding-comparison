import tempfile
import unittest
from pathlib import Path
from experiment import run, write_grid, reference, ALGS

class SearchTest(unittest.TestCase):
    def test_small_grids(self):
        for grid,want in [(['.'],0),(['..','..'],2),(['.#','#.'],-1),
                          (['.....','####.','.....','.####','.....'],16)]:
            with self.subTest(grid=grid), tempfile.TemporaryDirectory() as tmp:
                f=Path(tmp)/'grid'
                write_grid(f,grid)
                self.assertEqual(reference(grid),want)
                rows=run(f,3)
                self.assertEqual(len(rows),9)
                self.assertEqual({r['algorithm'] for r in rows},set(ALGS))
                for r in rows:
                    self.assertEqual(int(r['length']),want)
                    self.assertEqual(int(r['reachable']),int(want>=0))
                    self.assertGreaterEqual(int(r['expanded']),1)
                    self.assertLessEqual(int(r['expanded']),len(grid)**2)
                if grid==['..','..']:
                    # FIFO Dijkstra and BFS visit all 4; A* breaks ties toward goal.
                    self.assertEqual([int(r['expanded']) for r in rows[:3]],[4,4,3])

if __name__=='__main__':
    unittest.main()
