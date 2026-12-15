import { Navigate, Route, Routes } from "react-router-dom";
import EstadoApi from "./componentes/EstadoApi";
import Layout from "./componentes/Layout";
import Historial from "./paginas/Historial";
import Procesar from "./paginas/Procesar";
import Registrar from "./paginas/Registrar";

export default function App() {
  return (
    <Layout>
      <EstadoApi>
        <Routes>
          <Route path="/procesar" element={<Procesar />} />
          <Route path="/registrar" element={<Registrar />} />
          <Route path="/historial" element={<Historial />} />
          <Route path="*" element={<Navigate to="/procesar" replace />} />
        </Routes>
      </EstadoApi>
    </Layout>
  );
}
