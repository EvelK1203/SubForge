import unittest
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch
import video_queue as v

META=dict(seconds=60,audio=1,width=320,height=180,subtitles=0,bytes=5)

def fake_restore(folder,model):
    (folder/'restored.mp4').write_bytes(b'video')
    return 'restored'

class Queue(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.enterContext(patch.object(v,'HOME',self.root/'local'))
        self.enterContext(patch.object(v,'media',return_value=META))
        self.restore=self.enterContext(patch.object(v,'restoration',side_effect=fake_restore))
        self.movie=self.root/'test & 日本.mp4'
        self.movie.write_bytes(b'input')
        self.folder=v.create([self.movie,self.movie],None,'kiyo-v4')
        self.plan=v.read(self.folder/'queue.json')
    def run_jobs(self):
        return v.run(self.folder,lambda msg:None,threading.Event())
    def test_collision_and_resume(self):
        old=self.movie.with_suffix('.restored.mp4')
        old.write_bytes(b'old')
        result=self.run_jobs()
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['state'],'Done')
        self.assertEqual(old.read_bytes(),b'old')
        self.assertEqual(self.movie.read_bytes(),b'input')
        self.assertEqual(self.run_jobs(),result)
        self.assertEqual(self.restore.call_count,1)
    def test_delivery_failure(self):
        with patch.object(v,'deliver',side_effect=OSError('share down')):
            self.assertEqual(self.run_jobs()[0]['state'],'Failed')
        self.assertEqual(self.run_jobs()[0]['state'],'Done')
        self.assertEqual(self.restore.call_count,1)
    def test_skip(self):
        self.restore.side_effect=lambda *args:'skipped'
        self.assertEqual(self.run_jobs()[0]['state'],'Skipped')
        self.assertFalse(self.movie.with_suffix('.restored.mp4').exists())
    def test_changed_source(self):
        self.movie.write_bytes(b'new input')
        self.assertEqual(self.run_jobs()[0]['state'],'Failed')
        self.restore.assert_not_called()
    def test_translation_reused(self):
        self.plan['config']=[0,{},0,True,'large-v3',False,True,{},False,False,True]
        v.lc.write(self.folder/'queue.json',self.plan)
        en=self.movie.with_suffix('.en.srt')
        en.write_text('1\n00:00:01,000 --> 00:00:02,000\nHello.\n')
        def translate(cmd,folder,log):
            v.lc.write(folder/'translation.json',dict(file=str(en),stamp=v.stamp(en)))
            return 0
        with patch.object(v,'run_tool',side_effect=translate) as tr:
            self.restore.side_effect=RuntimeError('GPU busy')
            self.assertEqual(self.run_jobs()[0]['state'],'Failed')
            self.restore.side_effect=fake_restore
            result=self.run_jobs()[0]
            self.assertEqual(result['state'],'Done',result)
            self.assertEqual(tr.call_count,1)
            self.assertEqual(Path(result['destination']).with_suffix('.en.srt').read_bytes(),en.read_bytes())
    def test_invalid_output(self):
        for attr in (dict(audio=0),dict(seconds=9)):
            with self.assertRaises(ValueError):v.verify(META,dict(META,**attr))
        with self.assertRaises(ValueError):v.verify(META,META,True)
    def test_continue(self):
        second=self.root/'two.mp4'
        second.write_bytes(b'input')
        self.folder=v.create([self.movie,second],None,'kiyo-v4')
        self.movie.unlink()
        self.assertEqual([j['state'] for j in self.run_jobs()],['Failed','Done'])
    def test_real_video_header(self):
        try:import av,imageio_ffmpeg
        except ImportError:self.skipTest('Requires PyAV and imageio-ffmpeg')
        import subprocess
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','lavfi','-i','color=size=320x180:duration=1','-c:v','libx264','-y',str(self.movie)],check=True)
        self.assertEqual(real_media(self.movie)['width'],320)

real_media=v.media
