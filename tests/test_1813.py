import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock,patch
from contextlib import ExitStack
import numpy as np
import readings, safeguards, deep_whisper, library_cache, planning, profiles
import second_opinion, local, preflight

class Verification(unittest.TestCase):
    def test_clipped(self):
        original='バイトロットする勇気もないんでしょ'
        full='奪い取ろうとする勇気もないんでしょ'
        short='い取ろうとする勇気もないんでしょう'
        for pair in ([full,short],[short,full]):
            info=dict(audio_windows=pair,conflict=True)
            self.assertEqual(readings.select(original,info,{})[0],original)
            info['third_reading']=short
            self.assertEqual(readings.select(original,info,{})[0],original)
            info['third_reading']=full
            self.assertEqual(readings.select(original,info,{})[0],full)
            self.assertEqual(readings.select(original,info,{'バイト':'Baito'})[0],original)
        for prefix in ('私','ない','3','こんなにも'):
            self.assertFalse(readings.clipped([prefix+short,short]))
    def test_bad_draft_and_substitution(self):
        ja='ますますスキブラ目になってる'
        self.assertTrue(safeguards.revision(ja,'A ski trip.','A guess.',{}))
        self.assertTrue(safeguards.unsupported('奥さんありがとうございます','Mrs. Philosophy, thank you.',{}))
        for draft in ('A ski trip.','A new guess.'):
            state={'done':{'1':dict(en=draft,unsure=False)}}
            def api(path,payload=None):
                if path=='ps':return {'models':[]}
                if not payload.get('messages'):return {}
                self.assertEqual(payload['model'],'reviewer')
                self.assertNotIn('nearby',payload['messages'][1]['content'])
                return dict(message=dict(content=json.dumps(dict(supported=True,ambiguous=True,reason='fragment'))))
            second_opinion.run([(0,2100,ja)],set(),{},{},state,api,Mock(),Mock(),{},'primary','reviewer')
            self.assertEqual(state['done']['1']['en'],'[unclear]')
            self.assertEqual(state['dual']['1']['decision'],'unverified draft')
    def test_no_speculation(self):
        self.assertFalse(safeguards.validate(Mock(side_effect=RuntimeError('offline')),'m','何','What?',{})['supported'])
    def test_unconfirmed(self):
        row=dict(start=1,end=2,text='待ってください',no_speech_prob=.08,avg_logprob=-.22,compression_ratio=1.1,aligned=True)
        for other,count in ((dict(row),1),(dict(row,text='待ちません'),0),(dict(row,no_speech_prob=.42),0),(dict(row,start=3,end=4),0)):
            with patch.object(deep_whisper,'recognize',side_effect=[[dict(row)],[other]]):
                actual=deep_whisper.recheck_unconfirmed([], [row], np.ones(64000)*.01,0,None,Mock(),Mock())
                self.assertEqual(len(actual),count)
        with patch.object(deep_whisper,'recognize') as recognize:
            deep_whisper.recheck_unconfirmed([row],[row],np.ones(64000)*.01,0,None,Mock(),Mock())
            recognize.assert_not_called()
    def test_cache_and_time(self):
        settings=dict(start=0,profile=profiles.ULTIMATE,translation_model=safeguards.LARGE,deep_whisper=True,dual=True)
        retry=dict(settings,retry_unconfirmed=True)
        p=Path(__file__)
        args=0,'large-v3',0
        self.assertNotEqual(library_cache.identity(p,settings,*args),library_cache.identity(p,retry,*args))
        self.assertEqual(library_cache.primary_identity(p,settings,*args),library_cache.primary_identity(p,retry,*args))
        self.assertGreater(planning.estimate(retry,7200,True,True),planning.estimate(settings,7200,True,True))
        self.assertEqual(planning.estimate(settings,7200,False,False),0)

class Controls(unittest.TestCase):
    def test_preset_and_preflight(self):
        # Use actual Tcl variables and traces, with simulated display widgets.
        import tkinter as tk
        from tkinter import ttk
        interp=tk.Tcl()
        widget={}
        class Control:
            def __init__(self,*args,**kw):
                self.kw=kw
                self.index=0
                if 'text' in kw:widget[kw['text']]=self
            def bind(self,event,command):self.kw[event]=command
            def current(self,n=None):
                if n is not None:self.index=n
                return self.index
            def configure(self,**kw):self.kw.update(kw)
            def __getattr__(self,k):return lambda *a,**kw:None
        with tempfile.TemporaryDirectory() as tmp,ExitStack() as st:
            root=Mock()
            st.enter_context(patch.dict(os.environ,LOCALAPPDATA=tmp))
            st.enter_context(patch.object(tk,'_default_root',interp))
            st.enter_context(patch.object(tk,'Tk',return_value=root))
            st.enter_context(patch('branding.window_logo',return_value={}))
            st.enter_context(patch('sys.argv',['local.py',str(Path(tmp)/'Test.mp4')]))
            for module,names in ((tk,'Label Scale Listbox'),(ttk,'Frame LabelFrame Notebook Label Combobox Entry Button Checkbutton Separator Spinbox')):
                for name in names.split():st.enter_context(patch.object(module,name,Control))
            import model_compare
            st.enter_context(patch.object(model_compare,'panel',return_value=Control()))
            dialog=st.enter_context(patch.object(preflight,'dialog'))
            import sys
            def interact():
                controls=sys._getframe(1)
                while controls and controls.f_code.co_name!='main':controls=controls.f_back
                v=controls.f_locals
                def pick(name):
                    v['selected'].set(name)
                    v['picker'].kw['<<ComboboxSelected>>']()
                self.assertFalse(v['advanced_open'])
                v['toggle_advanced']()
                self.assertTrue(controls.f_locals['advanced_open'])
                v['toggle_advanced']()
                v['save_ja'].set(True)
                v['mode'].set('Embedded subtitles')
                for title,level,gap in [('Fast',50,'30'),('Balanced',65,'25'),(profiles.MAXIMUM,70,'20'),(profiles.ULTIMATE,70,'20')]:
                    pick(title)
                    self.assertEqual(v['selected'].get(),title)
                    self.assertEqual(v['level'].get(),level)
                    self.assertEqual(v['gap'].get(),gap)
                    self.assertTrue(v['save_ja'].get())
                    self.assertEqual(v['mode'].get(),'Embedded subtitles')
                v['retry_audio'].set(False)
                self.assertEqual(v['selected'].get(),'Custom')
                v['offset'].set('1:32:00')
                v['minutes'].set('5:00')
                v['action'].current(2)
                v['only'].set(True)
                v['comparison'].current(1)
                v['persist']()
                v['restore'](json.loads(v['prefs'].read_text()))
                self.assertEqual(v['selected'].get(),'Custom')
                self.assertFalse(v['retry_audio'].get())
                self.assertFalse(v['only'].get())
                self.assertEqual(v['action'].current(),0)
                self.assertEqual(v['comparison'].current(),0)
                self.assertEqual((v['offset'].get(),v['minutes'].get()),('0','0'))
                pick(profiles.ULTIMATE)
                widget['Check setup'].kw['command']()
                settings=dialog.call_args.args[2][1]
                self.assertEqual(settings['translation_model'],safeguards.LARGE)
                self.assertEqual(settings['reviewer'],safeguards.REVIEW)
                for key in ('retry_audio','target_audio','retry_unconfirmed','dual'):self.assertTrue(settings[key])
            root.mainloop.side_effect=interact
            local.main()
