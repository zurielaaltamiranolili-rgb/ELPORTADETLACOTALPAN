"""El Portal como programa de escritorio, con navegador integrado."""
import os, sys, threading
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget, QToolBar
from PySide6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage
from PySide6.QtWebEngineWidgets import QWebEngineView
from waitress import serve
import app as portal

LOCAL = "http://127.0.0.1:8000"

class Pagina(QWebEnginePage):
    def __init__(self, ventana, perfil, vista):
        super().__init__(perfil, vista); self.ventana = ventana
    def createWindow(self, tipo):  # enlaces nuevos: otra pestaña del mismo programa
        return self.ventana.pestana("Nueva", None, cerrable=True).page()

class Ventana(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("El Portal de Tlacotalpan"); self.resize(1280, 820)
        # perfil en disco: las sesiones de Facebook e Instagram se conservan
        carpeta = os.path.join(portal.AQUI, "navegador")
        self.perfil = QWebEngineProfile("ElPortal", self)
        self.perfil.setPersistentStoragePath(carpeta)
        self.perfil.setCachePath(os.path.join(carpeta, "cache"))
        self.perfil.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
        self.tabs = QTabWidget(documentMode=True, tabsClosable=True, movable=False)
        self.tabs.tabCloseRequested.connect(self.cerrar)
        self.setCentralWidget(self.tabs)
        barra = QToolBar(movable=False); self.addToolBar(barra)
        for nombre, accion in (("Atrás", lambda: self.vista().back()), ("Recargar", lambda: self.vista().reload()),
                               ("Inicio", lambda: self.vista().setUrl(self.vista().inicio))):
            barra.addAction(nombre, accion)
        self.fijas = 0
        for nombre, url in (("Noticias", LOCAL), ("Estadísticas", LOCAL + "/estadisticas"),
                            ("Facebook", "https://www.facebook.com/"), ("Instagram", "https://www.instagram.com/"),
                            ("Meta Business", "https://business.facebook.com/")):
            self.pestana(nombre, url); self.fijas += 1
        self.tabs.setCurrentIndex(0)
        self.tabs.currentChanged.connect(self.al_cambiar)
        self.setStyleSheet("QToolBar{background:#47563A;padding:4px} QToolButton{color:#F3E9D6;padding:6px 12px}"
            "QTabBar::tab{background:#F3E9D6;color:#1F2A1C;padding:10px 22px} QTabBar::tab:selected{background:#A7B08E}")

    def pestana(self, nombre, url, cerrable=False):
        v = QWebEngineView(); v.setPage(Pagina(self, self.perfil, v))
        v.inicio = QUrl(url or "about:blank")
        if url: v.setUrl(v.inicio)
        i = self.tabs.addTab(v, nombre); self.tabs.setCurrentIndex(i)
        if not cerrable:
            for lado in (self.tabs.tabBar().ButtonPosition.LeftSide, self.tabs.tabBar().ButtonPosition.RightSide):
                self.tabs.tabBar().setTabButton(i, lado, None)
        return v

    def vista(self): return self.tabs.currentWidget()
    def al_cambiar(self, i):
        if i == 1: self.vista().reload()  # cifras al día
    def cerrar(self, i):
        if i >= self.fijas: w = self.tabs.widget(i); self.tabs.removeTab(i); w.deleteLater()

if __name__ == "__main__":
    for tarea in (portal.escuchar, portal.horario, portal.reloj,
                  lambda: serve(portal.app, host="127.0.0.1", port=8000)):
        threading.Thread(target=tarea, daemon=True).start()
    qt = QApplication(sys.argv); v = Ventana(); v.show(); sys.exit(qt.exec())
