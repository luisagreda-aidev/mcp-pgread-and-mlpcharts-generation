"""
Tests para el motor de visualización del servidor MCP PostgreSQL.

Valida la funcionalidad de generación de gráficos con Matplotlib
según las especificaciones de la documentación técnica.
"""

import pytest
import json
import base64
import io
from unittest.mock import patch, MagicMock
from typing import List, Dict, Any

# Importar módulos del proyecto
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from visualization import (
    PlotConfig, 
    PlotGenerator, 
    create_plot_config_from_json,
    plot_generator
)


class TestPlotConfig:
    """Tests para la configuración de gráficos."""
    
    def test_plot_config_creation_basic(self):
        """Test creación básica de configuración de gráfico."""
        config = PlotConfig(
            plot_type="bar",
            x_column="categoria"
        )
        
        assert config.plot_type == "bar"
        assert config.x_column == "categoria"
        assert config.y_column is None
        assert config.figure_size == (10, 6)
        assert config.dpi == 150
        assert config.grid is True
    
    def test_plot_config_creation_complete(self):
        """Test creación completa de configuración de gráfico."""
        config = PlotConfig(
            plot_type="line",
            x_column="fecha",
            y_column="valor",
            title="Test Chart",
            x_label="X Axis",
            y_label="Y Axis",
            color="blue",
            figure_size=(12, 8),
            dpi=200,
            grid=False,
            legend=False
        )
        
        assert config.plot_type == "line"
        assert config.x_column == "fecha"
        assert config.y_column == "valor"
        assert config.title == "Test Chart"
        assert config.x_label == "X Axis"
        assert config.y_label == "Y Axis"
        assert config.color == "blue"
        assert config.figure_size == (12, 8)
        assert config.dpi == 200
        assert config.grid is False
        assert config.legend is False
    
    def test_plot_config_invalid_type(self):
        """Test validación de tipo de gráfico inválido."""
        with pytest.raises(ValueError, match="no soportado"):
            PlotConfig(
                plot_type="invalid_type",
                x_column="test"
            )
    
    def test_plot_config_environment_variables(self):
        """Test configuración desde variables de entorno."""
        with patch.dict(os.environ, {'PLOT_DPI': '300', 'MAX_FIGURE_SIZE': '15,10'}):
            config = PlotConfig(
                plot_type="bar",
                x_column="test",
                figure_size=(20, 20)  # Excede el máximo
            )
            
            assert config.dpi == 300
            assert config.figure_size == (15, 10)  # Limitado por MAX_FIGURE_SIZE


class TestCreatePlotConfigFromJson:
    """Tests para creación de configuración desde JSON."""
    
    def test_create_config_from_json_basic(self):
        """Test creación básica desde JSON."""
        json_config = json.dumps({
            "plot_type": "bar",
            "x_column": "categoria"
        })
        
        config = create_plot_config_from_json(json_config)
        
        assert config.plot_type == "bar"
        assert config.x_column == "categoria"
        assert config.y_column is None
    
    def test_create_config_from_json_complete(self):
        """Test creación completa desde JSON."""
        json_config = json.dumps({
            "plot_type": "line",
            "x_column": "fecha",
            "y_column": "valor",
            "title": "Test Chart",
            "x_label": "X Axis",
            "y_label": "Y Axis",
            "color": "blue",
            "figure_size": [12, 8],
            "dpi": 200,
            "grid": False,
            "legend": True,
            "marker": "o",
            "alpha": 0.8
        })
        
        config = create_plot_config_from_json(json_config)
        
        assert config.plot_type == "line"
        assert config.x_column == "fecha"
        assert config.y_column == "valor"
        assert config.title == "Test Chart"
        assert config.figure_size == (12, 8)
        assert config.dpi == 200
        assert config.grid is False
        assert config.legend is True
        assert config.marker == "o"
        assert config.alpha == 0.8
    
    def test_create_config_from_json_missing_required(self):
        """Test error con parámetros requeridos faltantes."""
        # Sin plot_type
        json_config = json.dumps({
            "x_column": "categoria"
        })
        
        with pytest.raises(ValueError, match="requeridos"):
            create_plot_config_from_json(json_config)
        
        # Sin x_column
        json_config = json.dumps({
            "plot_type": "bar"
        })
        
        with pytest.raises(ValueError, match="requeridos"):
            create_plot_config_from_json(json_config)
    
    def test_create_config_from_json_invalid_json(self):
        """Test error con JSON inválido."""
        invalid_json = "{ invalid json }"
        
        with pytest.raises(ValueError, match="JSON de configuración inválido"):
            create_plot_config_from_json(invalid_json)


class TestPlotGenerator:
    """Tests para el generador de gráficos."""
    
    def setup_method(self):
        """Configurar datos de prueba para cada test."""
        self.sample_data = [
            {"categoria": "A", "cantidad": 10, "valor": 100.5},
            {"categoria": "B", "cantidad": 15, "valor": 200.3},
            {"categoria": "C", "cantidad": 8, "valor": 150.7},
            {"categoria": "D", "cantidad": 12, "valor": 180.2}
        ]
        
        self.numeric_data = [
            {"valores": 1.5, "grupo": "X"},
            {"valores": 2.3, "grupo": "Y"},
            {"valores": 3.1, "grupo": "X"},
            {"valores": 4.7, "grupo": "Y"},
            {"valores": 2.8, "grupo": "X"}
        ]
        
        self.generator = PlotGenerator()
    
    def test_plot_generator_initialization(self):
        """Test inicialización del generador."""
        assert len(self.generator.supported_types) == 16  # Actualizado para incluir nuevos tipos
        assert "line" in self.generator.supported_types
        assert "bar" in self.generator.supported_types
        assert "scatter" in self.generator.supported_types
        assert "hist" in self.generator.supported_types
        assert "pie" in self.generator.supported_types
    
    def test_generate_bar_plot(self):
        """Test generación de gráfico de barras."""
        config = PlotConfig(
            plot_type="bar",
            x_column="categoria",
            y_column="cantidad",
            title="Test Bar Chart"
        )
        
        # Mock matplotlib para evitar generación real de imagen
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close') as mock_close:
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            # Mock savefig para retornar datos de imagen simulados
            mock_buffer = io.BytesIO(b'fake_image_data')
            mock_fig.savefig = MagicMock()
            
            with patch('io.BytesIO', return_value=mock_buffer):
                with patch('base64.b64encode', return_value=b'fake_base64_data'):
                    result = self.generator.generate_plot_from_data(self.sample_data, config)
                    
                    assert result == 'fake_base64_data'
                    mock_subplots.assert_called_once()
                    mock_close.assert_called_once()
    
    def test_generate_line_plot(self):
        """Test generación de gráfico de líneas."""
        config = PlotConfig(
            plot_type="line",
            x_column="categoria",
            y_column="valor",
            title="Test Line Chart",
            marker="o"
        )
        
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            mock_buffer = io.BytesIO(b'fake_image_data')
            with patch('io.BytesIO', return_value=mock_buffer):
                with patch('base64.b64encode', return_value=b'fake_base64_data'):
                    result = self.generator.generate_plot_from_data(self.sample_data, config)
                    
                    assert result == 'fake_base64_data'
                    mock_ax.plot.assert_called_once()
    
    def test_generate_scatter_plot(self):
        """Test generación de gráfico de dispersión."""
        config = PlotConfig(
            plot_type="scatter",
            x_column="cantidad",
            y_column="valor",
            title="Test Scatter Plot"
        )
        
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            mock_buffer = io.BytesIO(b'fake_image_data')
            with patch('io.BytesIO', return_value=mock_buffer):
                with patch('base64.b64encode', return_value=b'fake_base64_data'):
                    result = self.generator.generate_plot_from_data(self.sample_data, config)
                    
                    assert result == 'fake_base64_data'
                    mock_ax.scatter.assert_called_once()
    
    def test_generate_histogram(self):
        """Test generación de histograma."""
        config = PlotConfig(
            plot_type="hist",
            x_column="valores",
            title="Test Histogram",
            bins=10
        )
        
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            mock_buffer = io.BytesIO(b'fake_image_data')
            with patch('io.BytesIO', return_value=mock_buffer):
                with patch('base64.b64encode', return_value=b'fake_base64_data'):
                    result = self.generator.generate_plot_from_data(self.numeric_data, config)
                    
                    assert result == 'fake_base64_data'
                    mock_ax.hist.assert_called_once()
    
    def test_generate_pie_chart(self):
        """Test generación de gráfico de pastel."""
        config = PlotConfig(
            plot_type="pie",
            x_column="categoria",
            y_column="cantidad",
            title="Test Pie Chart"
        )
        
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            # Mock pie chart return values
            mock_ax.pie.return_value = ([], [], [])
            
            mock_buffer = io.BytesIO(b'fake_image_data')
            with patch('io.BytesIO', return_value=mock_buffer):
                with patch('base64.b64encode', return_value=b'fake_base64_data'):
                    result = self.generator.generate_plot_from_data(self.sample_data, config)
                    
                    assert result == 'fake_base64_data'
                    mock_ax.pie.assert_called_once()
    
    def test_generate_plot_empty_data(self):
        """Test error con datos vacíos."""
        config = PlotConfig(
            plot_type="bar",
            x_column="categoria",
            y_column="cantidad"
        )
        
        with pytest.raises(ValueError, match="No se proporcionaron datos"):
            self.generator.generate_plot_from_data([], config)
    
    def test_generate_plot_missing_column(self):
        """Test error con columna faltante."""
        config = PlotConfig(
            plot_type="bar",
            x_column="columna_inexistente",
            y_column="cantidad"
        )
        
        with pytest.raises(ValueError, match="Columnas faltantes"):
            self.generator.generate_plot_from_data(self.sample_data, config)
    
    def test_generate_plot_invalid_type(self):
        """Test error con tipo de gráfico inválido en tiempo de ejecución."""
        # Crear configuración con tipo inválido directamente
        config = PlotConfig.__new__(PlotConfig)
        config.plot_type = "invalid_type"
        config.x_column = "categoria"
        config.y_column = "cantidad"
        config.title = None
        config.x_label = None
        config.y_label = None
        config.color = None
        config.colors = None
        config.figure_size = (10, 6)
        config.dpi = 150
        config.grid = True
        config.legend = True
        config.style = 'default'
        config.marker = None
        config.line_style = None
        config.alpha = 1.0
        config.bins = 30
        config.rotation = 0
        config.tight_layout = True
        config.background_color = 'white'
        
        with pytest.raises(KeyError):
            self.generator.generate_plot_from_data(self.sample_data, config)
    
    def test_histogram_non_numeric_data(self):
        """Test histograma con datos no numéricos."""
        non_numeric_data = [
            {"categoria": "A", "texto": "abc"},
            {"categoria": "B", "texto": "def"},
            {"categoria": "C", "texto": "ghi"}
        ]
        
        config = PlotConfig(
            plot_type="hist",
            x_column="texto"
        )
        
        with pytest.raises(ValueError, match="No hay datos numéricos"):
            self.generator.generate_plot_from_data(non_numeric_data, config)


class TestPlotGeneratorIntegration:
    """Tests de integración para el generador de gráficos."""
    
    def test_global_plot_generator_instance(self):
        """Test que la instancia global del generador esté disponible."""
        assert plot_generator is not None
        assert isinstance(plot_generator, PlotGenerator)
        assert len(plot_generator.supported_types) > 0
    
    def test_end_to_end_plot_generation(self):
        """Test de generación de gráfico de extremo a extremo."""
        # Datos de prueba
        data = [
            {"mes": "Enero", "ventas": 1000},
            {"mes": "Febrero", "ventas": 1200},
            {"mes": "Marzo", "ventas": 900},
            {"mes": "Abril", "ventas": 1500}
        ]
        
        # Configuración JSON
        config_json = json.dumps({
            "plot_type": "bar",
            "x_column": "mes",
            "y_column": "ventas",
            "title": "Ventas Mensuales",
            "x_label": "Mes",
            "y_label": "Ventas ($)",
            "color": "lightblue",
            "grid": True
        })
        
        # Crear configuración
        config = create_plot_config_from_json(config_json)
        
        # Mock matplotlib para test
        with patch('matplotlib.pyplot.subplots') as mock_subplots, \
             patch('matplotlib.pyplot.close'):
            
            mock_fig = MagicMock()
            mock_ax = MagicMock()
            mock_subplots.return_value = (mock_fig, mock_ax)
            
            mock_buffer = io.BytesIO(b'test_image_data')
            with patch('io.BytesIO', return_value=mock_buffer):
                with patch('base64.b64encode', return_value=b'dGVzdF9pbWFnZV9kYXRh'):
                    result = plot_generator.generate_plot_from_data(data, config)
                    
                    # Verificar que se retorna Base64
                    assert result == 'dGVzdF9pbWFnZV9kYXRh'
                    
                    # Verificar que se llamaron las funciones correctas
                    mock_subplots.assert_called_once_with(figsize=(10, 6), dpi=150)
                    mock_ax.bar.assert_called_once()
                    mock_ax.set_title.assert_called_once_with("Ventas Mensuales", fontsize=14, fontweight='bold')
                    mock_ax.set_xlabel.assert_called_once_with("Mes", fontsize=12)
                    mock_ax.set_ylabel.assert_called_once_with("Ventas ($)", fontsize=12)
                    mock_ax.grid.assert_called_once_with(True, alpha=0.3)


if __name__ == "__main__":
    # Ejecutar tests
    pytest.main([__file__, "-v"])