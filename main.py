from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.progressbar import ProgressBar
from kivy.uix.spinner import Spinner
from kivy.clock import Clock
import requests, os, re, threading, time
CARPETA = "/storage/emulated/0/Download/MiDescargador"
os.makedirs(CARPETA, exist_ok=True)
class MiDescargador(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=15, spacing=10, **kwargs)
        self.bajando = False
        self.pausado = False
        self.total = 0
        self.add_widget(Label(text='DESCARGADOR - ToDus + TXT', font_size=20, bold=True, size_hint_y=None, height=40))
        self.add_widget(Label(text='Pega link o nombre del TXT:', size_hint_y=None, height=30))
        self.entrada = TextInput(hint_text='Link o txt_487.txt', multiline=False, size_hint_y=None, height=50)
        self.add_widget(self.entrada)
        self.tipo = Spinner(text='Todo - ZIP / APK / VIDEO', values=('Todo - ZIP / APK / VIDEO', 'Solo VIDEO', 'Solo ZIP / OBB', 'Solo APK'), size_hint_y=None, height=45)
        self.add_widget(self.tipo)
        fila = BoxLayout(orientation='horizontal', spacing=10, size_hint_y=None, height=55)
        self.btn = Button(text='DESCARGAR', background_color=(0, 0.7, 0, 1))
        self.btn.bind(on_press=self.empezar)
        self.btn_pausa = Button(text='PAUSA', background_color=(1, 0.7, 0, 1))
        self.btn_pausa.bind(on_press=self.pausar)
        fila.add_widget(self.btn)
        fila.add_widget(self.btn_pausa)
        self.add_widget(fila)
        self.lbl_tipo = Label(text='Tipo: --', font_size=16, bold=True)
        self.add_widget(self.lbl_tipo)
        self.lbl_peso = Label(text='Peso: --', font_size=18, bold=True)
        self.add_widget(self.lbl_peso)
        self.lbl_info = Label(text='0% - 0.0 MB / 0.0 MB', font_size=16)
        self.add_widget(self.lbl_info)
        self.barra = ProgressBar(max=100, value=0, size_hint_y=None, height=30)
        self.add_widget(self.barra)
        self.lbl_estado = Label(text='Esperando...', font_size=15)
        self.add_widget(self.lbl_estado)
        self.lbl_archivo = Label(text='Archivo: --', font_size=14)
        self.add_widget(self.lbl_archivo)
    def pausar(self, instance):
        if self.bajando:
            self.pausado = not self.pausado
            self.btn_pausa.text = 'SEGUIR' if self.pausado else 'PAUSA'
            self.lbl_estado.text = 'Pausado - No se pierde nada' if self.pausado else 'Siguiendo...'
    def es_todus(self, url):
        return 'todus' in url.lower()
    def empezar(self, instance):
        texto = self.entrada.text.strip()
        if not texto:
            self.lbl_estado.text = 'Pega un link o nombre del TXT'
            return
        if texto.endswith('.txt'):
            self.procesar_txt(texto)
        else:
            if self.es_todus(texto):
                self.lbl_tipo.text = 'Tipo: Bajando con ToDus - No gasta tus megas'
            else:
                self.lbl_tipo.text = 'Tipo: Bajando con megas normales'
            nombre = texto.split('?')[0].split('/')[-1] or 'archivo.bin'
            self.bajando = True
            self.pausado = False
            threading.Thread(target=self.bajar_con_resume, args=(texto, nombre), daemon=True).start()
    def procesar_txt(self, ruta):
        if not os.path.exists(ruta):
            for base in ["/storage/emulated/0/Download", "/storage/emulated/0/Download/Telegram", "/storage/emulated/0/Download/MiDescargador"]:
                ruta2 = os.path.join(base, ruta)
                if os.path.exists(ruta2):
                    ruta = ruta2
                    break
        if not os.path.exists(ruta):
            self.lbl_estado.text = f'No existe: {ruta}'
            return
        with open(ruta, 'r', encoding='utf-8', errors='ignore') as f:
            texto = f.read()
        m = re.search(r'Archivo:\s*(.+)', texto)
        nombre_original = m.group(1).strip() if m else 'archivo'
        parte = texto.split('---ENLACES---')[1] if '---ENLACES---' in texto else texto
        links = [l.strip() for l in parte.splitlines() if l.strip().startswith('http')]
        if not links:
            self.lbl_estado.text = 'No hay links en ese TXT'
            return
        tipo_elegido = self.tipo.text
        filtrados = []
        for l in links:
            ll = l.lower()
            if 'Solo VIDEO' in tipo_elegido and ('.mp4' in ll or '.mkv' in ll or '.mov' in ll):
                filtrados.append(l)
            elif 'Solo ZIP' in tipo_elegido and ('.zip' in ll or '.obb' in ll):
                filtrados.append(l)
            elif 'Solo APK' in tipo_elegido and '.apk' in ll:
                filtrados.append(l)
            elif 'Todo' in tipo_elegido:
                filtrados.append(l)
        if not filtrados:
            self.lbl_estado.text = f'No hay nada de {tipo_elegido} en ese TXT'
            return
        if filtrados and self.es_todus(filtrados[0]):
            self.lbl_tipo.text = 'Tipo: Bajando con ToDus - No gasta tus megas'
        else:
            self.lbl_tipo.text = 'Tipo: Bajando con megas normales'
        self.lbl_estado.text = f'Encontre {len(filtrados)} enlaces en el TXT. Bajando...'
        threading.Thread(target=self.bajar_lista, args=(filtrados, nombre_original), daemon=True).start()
    def bajar_lista(self, links, nombre_original):
        self.bajando = True
        archivos = []
        for i, link in enumerate(links, 1):
            nombre_parte = link.split('?')[0].split('/')[-1] or f"{nombre_original}.parte{i}"
            Clock.schedule_once(lambda dt, n=nombre_parte, idx=i, tot=len(links): setattr(self.lbl_archivo, 'text', f'Archivo {idx}/{tot}: {n}'), 0)
            self.bajar_con_resume(link, nombre_parte)
            archivos.append(os.path.join(CARPETA, nombre_parte))
            if not self.bajando:
                break
        if len(archivos) > 1:
            Clock.schedule_once(lambda dt: setattr(self.lbl_estado, 'text', 'Uniendo partes...'), 0)
            with open(os.path.join(CARPETA, nombre_original), 'wb') as salida:
                for p in archivos:
                    if os.path.exists(p):
                        with open(p, 'rb') as pf:
                            salida.write(pf.read())
                        os.remove(p)
            Clock.schedule_once(lambda dt: setattr(self.lbl_estado, 'text', f'UNIDO: {nombre_original}'), 0)
        self.bajando = False
    def sacar_peso(self, url):
        headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://apkaward.com/"}
        try:
            r = requests.head(url, headers=headers, allow_redirects=True, timeout=20)
            total = int(r.headers.get('Content-Length', 0))
            if total > 0:
                return total
        except:
            pass
        try:
            r2 = requests.get(url, headers={**headers, "Range": "bytes=0-0"}, allow_redirects=True, timeout=20, stream=True)
            cr = r2.headers.get('Content-Range', '')
            if '/' in cr:
                return int(cr.split('/')[-1])
            r2.close()
        except:
            pass
        return 0
    def bajar_con_resume(self, url, nombre):
        ruta_final = os.path.join(CARPETA, nombre)
        ruta_part = ruta_final + ".part"
        headers_base = {"User-Agent": "Mozilla/5.0", "Referer": "https://apkaward.com/"}
        total = self.sacar_peso(url)
        self.total = total
        Clock.schedule_once(lambda dt: setattr(self.lbl_peso, 'text', f'Peso: {total/(1024*1024):.1f} MB'), 0)
        Clock.schedule_once(lambda dt: setattr(self.lbl_archivo, 'text', f'Archivo: {nombre}'), 0)
        if os.path.exists(ruta_final) and total > 0 and os.path.getsize(ruta_final) == total:
            Clock.schedule_once(lambda dt: setattr(self.lbl_estado, 'text', 'Ya lo tienes completo'), 0)
            return
        bajado_antes = os.path.getsize(ruta_part) if os.path.exists(ruta_part) else 0
        if bajado_antes > 0:
            Clock.schedule_once(lambda dt, b=bajado_antes: setattr(self.lbl_estado, 'text', f'Encontre {b/(1024*1024):.1f} MB ya bajados, sigo donde quedo'), 0)
        while True:
            try:
                while self.pausado:
                    time.sleep(1)
                bajado = os.path.getsize(ruta_part) if os.path.exists(ruta_part) else 0
                headers = {**headers_base}
                if bajado > 0:
                    headers["Range"] = f"bytes={bajado}-"
                with requests.get(url, headers=headers, allow_redirects=True, timeout=30, stream=True) as resp:
                    if bajado > 0 and resp.status_code == 200:
                        bajado = 0
                        open(ruta_part, 'wb').close()
                    with open(ruta_part, 'ab') as f:
                        for chunk in resp.iter_content(chunk_size=256*1024):
                            while self.pausado:
                                time.sleep(1)
                            if chunk:
                                f.write(chunk)
                                bajado += len(chunk)
                                pct = (bajado/total*100) if total else 0
                                Clock.schedule_once(lambda dt, p=pct, b=bajado, t=total: self.actualizar(p, b, t), 0)
                if total == 0 or bajado >= total:
                    os.rename(ruta_part, ruta_final)
                    Clock.schedule_once(lambda dt: setattr(self.lbl_estado, 'text', f'Terminado: {nombre}'), 0)
                    break
                time.sleep(3)
                continue
            except:
                Clock.schedule_once(lambda dt: setattr(self.lbl_estado, 'text', 'Sin internet / Modo avion... Espero 5s, NO se pierde nada'), 0)
                time.sleep(5)
                continue
    def actualizar(self, pct, bajado, total):
        self.barra.value = pct
        self.lbl_info.text = f'{pct:.1f}% - {bajado/(1024*1024):.1f} MB / {total/(1024*1024):.1f} MB'
class MiApp(App):
    def build(self):
        return MiDescargador()
if __name__ == '__main__':
    MiApp().run()
