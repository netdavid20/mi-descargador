from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.progressbar import ProgressBar
from kivy.clock import Clock
import os, re, threading, requests, zipfile
from kivy.utils import platform
if platform == 'android':
    from android.storage import primary_external_storage_path
    BASE = os.path.join(primary_external_storage_path(), 'Download', 'ToDusS3')
else:
    BASE = os.path.join(os.path.expanduser('~'), 'Downloads', 'ToDusS3')
os.makedirs(BASE, exist_ok=True)

class MainLayout(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=10, spacing=10, **kwargs)
        self.txt_path = None
        self.add_widget(Label(text='DESCARGADOR ToDus S3', font_size=22, size_hint_y=None, height=40))
        self.add_widget(Label(text='Pega enlaces S3 o elige un TXT:', size_hint_y=None, height=30))
        self.links_input = TextInput(hint_text='Pega aqui los enlaces, uno por linea', multiline=True, size_hint_y=0.4)
        self.add_widget(self.links_input)
        btn_txt = Button(text='1. ELEGIR TXT CON ENLACES', size_hint_y=None, height=50)
        btn_txt.bind(on_press=self.elegir_txt)
        self.add_widget(btn_txt)
        self.lbl_txt = Label(text='Ningun TXT elegido', size_hint_y=None, height=30)
        self.add_widget(self.lbl_txt)
        self.nombre_input = TextInput(hint_text='Nombre final: video.mp4 o archivo.zip', multiline=False, size_hint_y=None, height=45)
        self.add_widget(self.nombre_input)
        btn_down = Button(text='2. DESCARGAR Y UNIR TODO', size_hint_y=None, height=60)
        btn_down.bind(on_press=self.empezar)
        self.add_widget(btn_down)
        self.prog = ProgressBar(max=100, value=0, size_hint_y=None, height=20)
        self.add_widget(self.prog)
        self.lbl = Label(text='Listo para descargar', size_hint_y=None, height=40)
        self.add_widget(self.lbl)

    def elegir_txt(self, *a):
        try:
            from plyer import filechooser
            f = filechooser.open_file(filters=['*.txt'])
            if f and len(f) > 0:
                self.txt_path = f[0]
                self.lbl_txt.text = 'TXT: ' + os.path.basename(self.txt_path)
                with open(self.txt_path, 'r', errors='ignore') as fh:
                    self.links_input.text = fh.read()
        except Exception as e:
            self.lbl_txt.text = 'No abrio selector, pega los enlaces a mano'

    def empezar(self, *a):
        threading.Thread(target=self.descargar_todo, daemon=True).start()

    def descargar_todo(self):
        def msg(t, p=None):
            Clock.schedule_once(lambda dt: self._ui(t, p))
        texto = self.links_input.text.strip()
        if not texto and self.txt_path:
            try:
                with open(self.txt_path, 'r', errors='ignore') as fh:
                    texto = fh.read()
            except: pass
        links = re.findall(r'https?://\S+', texto)
        if not links:
            msg('No hay enlaces! Pega enlaces o elige un TXT'); return
        nombre = self.nombre_input.text.strip()
        if not nombre:
            base = links[0].split('?')[0].split('/')[-1]
            nombre = re.sub(r'\.\d+$', '', base)
            if not nombre: nombre = 'archivo_unido'
        msg(f'Encontrados {len(links)} enlaces', 5)
        partes = []
        for i, url in enumerate(links):
            try:
                msg(f'Descargando parte {i+1}/{len(links)}...', int((i/len(links))*80))
                r = requests.get(url, stream=True, timeout=60)
                p = os.path.join(BASE, f'parte_{i:03d}.tmp')
                with open(p, 'wb') as f:
                    for chunk in r.iter_content(8192):
                        if chunk: f.write(chunk)
                partes.append(p)
            except Exception as e:
                msg(f'Error en parte {i+1}: {e}'); return
        msg('Uniendo partes...', 90)
        final = os.path.join(BASE, nombre)
        with open(final, 'wb') as out:
            for p in partes:
                with open(p, 'rb') as f:
                    out.write(f.read())
                os.remove(p)
        if final.lower().endswith('.zip'):
            try:
                msg('Descomprimiendo ZIP...', 95)
                with zipfile.ZipFile(final, 'r') as z:
                    z.extractall(BASE)
                msg('LISTO! ZIP unido y descomprimido')
            except Exception as e:
                msg(f'Unido pero no descomprimio: {e}')
        else:
            msg(f'LISTO! Guardado en Descargas/ToDusS3/{nombre}')
        Clock.schedule_once(lambda dt: setattr(self.prog, 'value', 100))

    def _ui(self, t, p=None):
        self.lbl.text = t
        if p is not None: self.prog.value = p

class ToDusApp(App):
    def build(self):
        return MainLayout()
ToDusApp().run()
