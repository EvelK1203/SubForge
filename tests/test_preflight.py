import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess

import imageio_ffmpeg
import hardsub
import library_cache as cache
import local
import preflight as pf
import profiles
import quality


class PreflightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.clip=Path(cls.tmp.name)/'source.mp4'
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','lavfi',
                        '-i','color=size=128x96:duration=3','-f','lavfi','-i','sine=duration=3',
                        '-c:v','libx264','-c:a','aac',str(cls.clip)],check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.enterContext(patch.dict(os.environ,LOCALAPPDATA=str(self.folder/'profile')))
        quality.reports().mkdir(parents=True)
        self.mp=self.folder/'Movie テスト.mp4'
        self.mp.write_bytes(self.clip.read_bytes())
        self.caption='1\n00:00:00,100 --> 00:00:01,500\nおはよう\n\n'
        self.s=dict(start=0,only=False,compare=0,profile=profiles.MAXIMUM,cache=True)
        self.opts=[0,self.s,0,True,'large-v3',False,True,{},False,False,True]
        self.tags=self.enterContext(patch.object(pf,'tags',return_value={'qwen3:14b'}))
        self.model=self.enterContext(patch.object(pf,'check_speech'))

    def review(self,*files):
        errors,warnings,lines=pf.inspect(files or [self.mp],self.opts)
        return '\n'.join(errors),'\n'.join(warnings),'\n'.join(lines)

    def test_mixed_failures(self):
        self.opts[2]=1
        self.s['start']=1
        self.model.side_effect=lambda name: self.fail('missing') if name==profiles.KOTOBA else None
        missing=self.folder/'unavailable'/'lost.mp4'
        errors,warnings,_=self.review(self.mp,missing)
        for reason in ('Track 2','Prepare Kotoba.cmd','destination check failed','lost.mp4'):
            self.assertIn(reason,errors)
        self.assertIn('Preview',warnings)

    def test_batch_without_reservations(self):
        files=[self.folder/f'batch-{i}.mp4' for i in range(12)]
        for path in files:path.write_bytes(self.clip.read_bytes())
        cache.queuefile().write_text('old queue')
        before=set(self.folder.rglob('*'))
        errors,warnings,lines=self.review(*files)
        self.assertFalse(errors or warnings,(errors,warnings))
        self.assertEqual(lines.count('fresh speech'),12)
        self.assertEqual(set(self.folder.rglob('*')),before)
        self.assertEqual(cache.queuefile().read_text(),'old queue')
        self.assertEqual(self.model.call_count,2)
        self.assertEqual(self.tags.call_count,1)

    def test_srt(self):
        p=self.folder/'Movie.jp.srt'
        p.write_text(self.caption,encoding='utf8')
        self.s.update(profile=profiles.ULTIMATE,ai=True,quiet_scan=True,target_audio=True)
        errors,_,lines=self.review(p)
        self.assertFalse(errors,errors)
        self.assertIn('Movie.en.srt',lines)
        self.model.assert_not_called()
        p.write_text('broken')
        self.assertIn('Invalid SRT',self.review(p)[0])

    def test_speech_only_and_compare(self):
        self.s.update(only=True)
        self.assertIn('Japanese transcript only',self.review()[1])
        self.s.update(only=False,compare=2)
        errors,warnings,lines=self.review()
        self.assertFalse(errors,errors)
        self.assertIn('Diagnostic',warnings)
        self.assertIn('comparison.txt',lines)
        self.tags.assert_not_called()

    def test_collision_and_reuse(self):
        self.mp.with_suffix('.en.srt').write_text('prior job')
        self.assertIn('.v15.en.srt',self.review()[2])
        _,out,_=local.plan_paths(self.mp,*self.opts[:8],print)
        self.assertIn('.v15.en.srt',out.name)
        out.write_text('done')
        self.tags.reset_mock()
        self.model.reset_mock()
        self.assertIn('reuse completed English',self.review()[2])
        self.tags.assert_not_called()
        self.model.assert_not_called()

    def test_partial_and_full_cache(self):
        key=cache.primary_identity(self.mp,self.s,0,'large-v3',0)
        data=[[],{}]
        cache.write(cache.entry(key),dict(key=key,data=data,checksum=quality.signature([key,data])))
        self.assertIn('partial recognition',self.review()[2])
        cache.put(self.mp,self.s,0,'large-v3',0,self.caption,lambda _:None)
        self.assertIn('Japanese speech cache',self.review()[2])
        self.opts[0]=1
        self.assertIn('full speech cache',self.review()[2])
        self.s['start']=2
        self.assertIn('fresh speech',self.review()[2])
        self.s.update(start=0,fresh=True)
        self.assertIn('fresh speech',self.review()[2])

    def test_exports(self):
        self.opts[8]=True
        self.s['mkv']=True
        self.mp.with_suffix('.subtitled.mkv').touch()
        self.assertIn('.subtitled-2.mkv',self.review()[2])
        self.opts[8]=False
        self.s['burn']=hardsub.options(dict(target='Constant quality'))
        self.opts[0]=1
        errors,warnings,lines=self.review()
        self.assertFalse(errors,errors)
        self.assertIn('constant quality',warnings)
        self.assertIn('.hardsub.preview-0-1.mp4',lines)

    def test_ultimate(self):
        self.s.update(profile=profiles.ULTIMATE,dual=True,ai=True)
        self.tags.return_value=set()
        errors,_,_=self.review()
        for item in ['ollama pull gemma3:12b','ollama pull qwen3:14b','Prepare Ultimate.cmd']:
            self.assertIn(item,errors)

    def test_failed_probe_cleanup(self):
        before=set(self.folder.iterdir())
        with patch.object(Path,'rename',side_effect=PermissionError('denied')):
            self.assertIn('denied',self.review()[0])
        self.assertEqual(set(self.folder.iterdir()),before)

    def test_cached_speech_to_japanese(self):
        self.s.update(only=True,open=False)
        cache.put(self.mp,self.s,0,'large-v3',0,self.caption,lambda _:None)
        messages=[]
        with patch.object(local,'transcribe',side_effect=AssertionError):
            local.execute([self.mp],*self.opts[:4],messages.append,*self.opts[4:])
        self.assertEqual(local.parse(self.mp.with_suffix('.ja.srt'))[0][2],'おはよう')

    def test_reuse_to_embedded_video(self):
        import embed
        self.s.update(open=False,auto=False)
        self.opts[8]=True
        _,out,_=local.plan_paths(self.mp,*self.opts[:8],print)
        out.write_text(self.caption.replace('おはよう','Good morning.'),encoding='utf8')
        messages=[]
        with patch.object(local,'ready',side_effect=AssertionError):
            local.execute([self.mp],*self.opts[:4],messages.append,*self.opts[4:])
        self.assertIn('1/1 completed',' '.join(messages))
        self.assertIn('eng',embed.diagnose(self.mp.with_suffix('.subtitled.mp4')))

    def test_new_translation_and_export(self):
        p=self.folder/'Only.jp.srt'
        p.write_text(self.caption,encoding='utf8')
        self.s.update(open=False,auto=False)
        messages=[]
        with patch.object(local,'ready'),patch.object(local,'api',return_value={}),patch.object(local,'request',
                return_value={'1':{'en':'Good morning!','unsure':False}}):
            local.execute([p],*self.opts[:4],messages.append,*self.opts[4:])
        self.assertTrue((self.folder/'Only.en.srt').exists(),messages)

    def test_generated_and_out_of_space(self):
        p=self.mp.with_suffix('.subtitled.mp4')
        p.write_bytes(self.clip.read_bytes())
        with patch.object(pf,'probe',return_value=1):
            _,warnings,_=self.review(p)
        self.assertIn('exceeds available',warnings)
        self.assertIn('previous export',warnings)

    def test_nvidia_only(self):
        import types
        self.s['burn']=hardsub.options(dict(target='Constant quality',encoder='NVIDIA only'))
        with patch.object(pf.subprocess,'run',return_value=types.SimpleNamespace(returncode=1)):
            self.assertIn('NVIDIA only',self.review()[0])
