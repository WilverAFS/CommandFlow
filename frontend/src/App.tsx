import { useCallback, useEffect, useState } from "react";
import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import Consola from "./components/Consola";
import PanelDispositivos from "./components/PanelDispositivos";
import Ayuda from "./pages/Ayuda";
import Dashboard from "./pages/Dashboard";
import Historial from "./pages/Historial";
import Notificaciones from "./pages/Notificaciones";
import {
  listarDispositivos,
  salud,
  type DatosEjecucion,
  type Dispositivo,
  type Salud,
} from "./services/api";
import "./App.css";

type Tema = "oscuro" | "claro";

const CLAVE_TEMA = "commandflow-tema";

function temaInicial(): Tema {
  const guardado = localStorage.getItem(CLAVE_TEMA);
  if (guardado === "claro" || guardado === "oscuro") return guardado;
  return "oscuro";
}

/** App: header, navbar y footer viven fuera de <Routes>, así que no se
 * remontan al cambiar de vista; solo cambia el <main>.
 */
function App() {
  const [dispositivos, setDispositivos] = useState<Dispositivo[]>([]);
  const [saludApi, setSaludApi] = useState<Salud | null>(null);
  const [tema, setTema] = useState<Tema>(temaInicial);
  const [menuAbierto, setMenuAbierto] = useState(false);

  const recargarDispositivos = useCallback(() => {
    listarDispositivos()
      .then(setDispositivos)
      .catch(() => setDispositivos([]));
  }, []);

  useEffect(() => {
    recargarDispositivos();
    salud().then(setSaludApi).catch(() => setSaludApi(null));
  }, [recargarDispositivos]);

  useEffect(() => {
    document.documentElement.dataset.tema = tema;
    localStorage.setItem(CLAVE_TEMA, tema);
  }, [tema]);

  function alEjecutar(_datos: DatosEjecucion) {
    // Tras ejecutar, el panel vuelve a pedir el estado actual.
    recargarDispositivos();
  }

  return (
    <div className="aplicacion">
      <header className="cabecera">
        <img src="/favicon.svg" alt="" className="logo-neon" width={48} height={48} />
        <div>
          <h1>CommandFlow</h1>
          <p>Centro de control de dispositivos por instrucciones.</p>
        </div>
        <button
          type="button"
          className="boton-secundario"
          onClick={() =>
            setTema((actual) => (actual === "oscuro" ? "claro" : "oscuro"))
          }
          aria-label={
            tema === "oscuro"
              ? "Cambiar a modo claro"
              : "Cambiar a modo oscuro"
          }
        >
          {tema === "oscuro" ? "☀️ Modo claro" : "🌙 Modo oscuro"}
        </button>
      </header>

      <nav aria-label="Navegación principal">
        <button
          type="button"
          className="boton-menu"
          onClick={() => setMenuAbierto((abierto) => !abierto)}
          aria-expanded={menuAbierto}
          aria-label={menuAbierto ? "Cerrar menú" : "Abrir menú"}
        >
          ☰ Menú
        </button>
        <div
          className={menuAbierto ? "enlaces-nav nav-abierta" : "enlaces-nav"}
        >
          <NavLink to="/" onClick={() => setMenuAbierto(false)}>
            Dashboard
          </NavLink>
          <NavLink to="/consola" onClick={() => setMenuAbierto(false)}>
            Consola
          </NavLink>
          <NavLink to="/dispositivos" onClick={() => setMenuAbierto(false)}>
            Dispositivos
          </NavLink>
          <NavLink to="/notificaciones" onClick={() => setMenuAbierto(false)}>
            Notificaciones
          </NavLink>
          <NavLink to="/historial" onClick={() => setMenuAbierto(false)}>
            Historial
          </NavLink>
          <NavLink to="/ayuda" onClick={() => setMenuAbierto(false)}>
            Ayuda
          </NavLink>
        </div>
      </nav>

      <p role="status" className="estado-api">
        {saludApi
          ? `API: en línea · Base de datos: ${saludApi.data.database} · v${saludApi.data.version}`
          : "API: sin conexión. Verifica que el backend esté corriendo."}
      </p>

      <main>
        <Routes>
          <Route
            path="/"
            element={
              <Dashboard dispositivos={dispositivos} alEjecutar={alEjecutar} />
            }
          />
          <Route path="/consola" element={<Consola alEjecutar={alEjecutar} />} />
          <Route
            path="/dispositivos"
            element={<PanelDispositivos dispositivos={dispositivos} />}
          />
          <Route path="/notificaciones" element={<Notificaciones />} />
          <Route path="/historial" element={<Historial />} />
          <Route path="/ayuda" element={<Ayuda />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      <footer>
        <p>
          CommandFlow · Lenguajes y Autómatas II · Instituto Tecnológico de
          Oaxaca
        </p>
      </footer>
    </div>
  );
}

export default App;
