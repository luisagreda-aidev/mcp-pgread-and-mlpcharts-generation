"""
Motor de Visualización para el Servidor MCP PostgreSQL.

Este módulo implementa la generación de gráficos dinámicos con Matplotlib
siguiendo las especificaciones de la documentación técnica.
"""

import os
import io
import base64
import json
import warnings
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
from datetime import datetime, date

from logging_config import get_logger

# Configurar Matplotlib para modo headless (sin GUI)
matplotlib.use('Agg')

# Suprimir warnings de matplotlib para logs más limpios
warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')

# Logger para visualización
viz_logger = get_logger("visualization")


@dataclass
class PlotConfig:
    """
    Configuración para la generación de gráficos.
    
    Encapsula todos los parámetros necesarios para generar
    visualizaciones dinámicas según las especificaciones.
    """
    plot_type: str
    x_column: str
    y_column: Optional[str] = None
    title: Optional[str] = None
    x_label: Optional[str] = None
    y_label: Optional[str] = None
    color: Optional[str] = None
    colors: Optional[List[str]] = None
    figure_size: Tuple[int, int] = (10, 6)
    dpi: int = 150
    grid: bool = True
    legend: bool = True
    style: str = 'default'
    
    # Configuraciones específicas por tipo de gráfico
    marker: Optional[str] = None
    line_style: Optional[str] = None
    alpha: float = 1.0
    bins: int = 30  # Para histogramas
    
    # Configuraciones avanzadas
    rotation: int = 0  # Rotación de etiquetas X
    tight_layout: bool = True
    background_color: str = 'white'
    
    # Configuraciones para gráficos avanzados
    subplot_rows: int = 1
    subplot_cols: int = 1
    subplot_configs: Optional[List[Dict[str, Any]]] = None
    error_column: Optional[str] = None
    group_column: Optional[str] = None
    size_column: Optional[str] = None
    
    def __post_init__(self):
        """Validación y configuración por defecto después de inicialización."""
        # Validar tipo de gráfico
        valid_types = [
            'line', 'bar', 'scatter', 'hist', 'pie', 'area', 'box', 'heatmap',
            'violin', 'hexbin', 'step', 'stem', 'errorbar', 'stackedbar', 
            'multiline', 'subplot'
        ]
        if self.plot_type not in valid_types:
            raise ValueError(f"Tipo de gráfico '{self.plot_type}' no soportado. Tipos válidos: {valid_types}")
        
        # Configuraciones adicionales para gráficos avanzados
        self.subplot_rows: int = 1
        self.subplot_cols: int = 1
        self.subplot_configs: Optional[List[Dict[str, Any]]] = None
        self.error_column: Optional[str] = None
        self.group_column: Optional[str] = None
        self.size_column: Optional[str] = None
        
        # Configurar DPI desde variables de entorno
        env_dpi = os.getenv("PLOT_DPI")
        if env_dpi:
            try:
                self.dpi = int(env_dpi)
            except ValueError:
                pass
        
        # Configurar tamaño máximo desde variables de entorno
        max_size = os.getenv("MAX_FIGURE_SIZE", "20,15")
        try:
            max_width, max_height = map(int, max_size.split(','))
            if self.figure_size[0] > max_width or self.figure_size[1] > max_height:
                self.figure_size = (min(self.figure_size[0], max_width), 
                                  min(self.figure_size[1], max_height))
        except ValueError:
            pass
        
        # Validar configuraciones de subplot
        if self.plot_type == 'subplot':
            if not self.subplot_configs:
                raise ValueError("subplot requiere configuración de subplot_configs")
            if self.subplot_rows * self.subplot_cols < len(self.subplot_configs):
                raise ValueError("Número de subplots insuficiente para las configuraciones")


class PlotGenerator:
    """
    Generador de gráficos dinámicos con Matplotlib.
    
    Implementa la funcionalidad de visualización especificada
    en la documentación técnica del servidor MCP.
    """
    
    def __init__(self):
        """Inicializa el generador de gráficos."""
        self.supported_types = {
            'line': self._create_line_plot,
            'bar': self._create_bar_plot,
            'scatter': self._create_scatter_plot,
            'hist': self._create_histogram,
            'pie': self._create_pie_chart,
            'area': self._create_area_plot,
            'box': self._create_box_plot,
            'heatmap': self._create_heatmap,
            'violin': self._create_violin_plot,
            'hexbin': self._create_hexbin_plot,
            'step': self._create_step_plot,
            'stem': self._create_stem_plot,
            'errorbar': self._create_errorbar_plot,
            'stackedbar': self._create_stacked_bar_plot,
            'multiline': self._create_multiline_plot,
            'subplot': self._create_subplot_plot
        }
        
        # Configurar estilos disponibles
        self.available_styles = plt.style.available
        
        viz_logger.info(f"PlotGenerator inicializado con {len(self.supported_types)} tipos de gráficos")
    
    def _generate_subplots(self, fig, df: pd.DataFrame, config: PlotConfig) -> None:
        """Genera múltiples subplots en una figura."""
        if not config.subplot_configs:
            raise ValueError("subplot_configs requerido para subplots")
        
        rows = config.subplot_rows
        cols = config.subplot_cols
        
        for i, subplot_config in enumerate(config.subplot_configs):
            if i >= rows * cols:
                break
                
            ax = fig.add_subplot(rows, cols, i + 1)
            
            # Crear configuración temporal para este subplot
            temp_config = PlotConfig(
                plot_type=subplot_config.get('plot_type', 'line'),
                x_column=subplot_config.get('x_column'),
                y_column=subplot_config.get('y_column'),
                title=subplot_config.get('title'),
                x_label=subplot_config.get('x_label'),
                y_label=subplot_config.get('y_label'),
                color=subplot_config.get('color'),
                marker=subplot_config.get('marker'),
                alpha=subplot_config.get('alpha', 1.0)
            )
            
            # Filtrar datos si se especifica
            subplot_df = df
            if 'filter' in subplot_config:
                filter_config = subplot_config['filter']
                column = filter_config.get('column')
                value = filter_config.get('value')
                if column and column in df.columns:
                    subplot_df = df[df[column] == value]
            
            # Generar subplot
            plot_func = self.supported_types[temp_config.plot_type]
            plot_func(ax, subplot_df, temp_config)
            
            # Aplicar configuraciones específicas del subplot
            if temp_config.title:
                ax.set_title(temp_config.title, fontsize=10)
            if temp_config.x_label:
                ax.set_xlabel(temp_config.x_label, fontsize=9)
            if temp_config.y_label:
                ax.set_ylabel(temp_config.y_label, fontsize=9)
            
            ax.grid(True, alpha=0.3)
    
    def generate_plot_from_data(
        self, 
        data: List[Dict[str, Any]], 
        config: PlotConfig
    ) -> str:
        """
        Genera un gráfico a partir de datos y configuración.
        
        Args:
            data: Lista de diccionarios con los datos
            config: Configuración del gráfico
            
        Returns:
            Imagen del gráfico codificada en Base64
        """
        if not data:
            raise ValueError("No se proporcionaron datos para generar el gráfico")
        
        try:
            # Convertir datos a DataFrame para facilitar manipulación
            df = pd.DataFrame(data)
            
            # Validar que las columnas existen
            self._validate_columns(df, config)
            
            # Configurar estilo de matplotlib
            self._setup_plot_style(config)
            
            # Crear figura
            fig, ax = plt.subplots(figsize=config.figure_size, dpi=config.dpi)
            
            # Manejar subplots especiales
            if config.plot_type == 'subplot':
                self._generate_subplots(fig, df, config)
            else:
                # Generar el gráfico específico
                plot_func = self.supported_types[config.plot_type]
                plot_func(ax, df, config)
            
            # Aplicar configuraciones generales
            self._apply_general_config(ax, fig, config)
            
            # Convertir a Base64
            image_base64 = self._convert_to_base64(fig)
            
            # Limpiar memoria
            plt.close(fig)
            
            viz_logger.info(f"Gráfico {config.plot_type} generado exitosamente")
            return image_base64
            
        except Exception as e:
            viz_logger.error(f"Error generando gráfico: {e}")
            # Asegurar limpieza en caso de error
            plt.close('all')
            raise ValueError(f"Error generando gráfico: {e}")
    
    def _validate_columns(self, df: pd.DataFrame, config: PlotConfig) -> None:
        """Valida que las columnas requeridas existen en los datos."""
        required_columns = [config.x_column]
        
        if config.y_column:
            required_columns.append(config.y_column)
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"Columnas faltantes en los datos: {missing_columns}")
        
        # Validaciones específicas por tipo de gráfico
        if config.plot_type == 'heatmap' and len(df.columns) < 2:
            raise ValueError("Heatmap requiere al menos 2 columnas numéricas")
        
        if config.plot_type in ['hexbin', 'errorbar'] and not config.y_column:
            raise ValueError(f"{config.plot_type} requiere y_column")
        
        if config.plot_type in ['stackedbar', 'multiline'] and not config.group_column:
            raise ValueError(f"{config.plot_type} requiere group_column")
        
        if config.plot_type == 'subplot' and not config.subplot_configs:
            raise ValueError("subplot requiere subplot_configs")
    
    def _setup_plot_style(self, config: PlotConfig) -> None:
        """Configura el estilo de matplotlib."""
        if config.style in self.available_styles:
            plt.style.use(config.style)
        else:
            plt.style.use('default')
            viz_logger.warning(f"Estilo '{config.style}' no disponible, usando 'default'")
    
    def _apply_general_config(self, ax, fig, config: PlotConfig) -> None:
        """Aplica configuraciones generales al gráfico."""
        # Título
        if config.title:
            ax.set_title(config.title, fontsize=14, fontweight='bold')
        
        # Etiquetas de ejes
        if config.x_label:
            ax.set_xlabel(config.x_label, fontsize=12)
        
        if config.y_label:
            ax.set_ylabel(config.y_label, fontsize=12)
        
        # Grid
        if config.grid:
            ax.grid(True, alpha=0.3)
        
        # Leyenda
        if config.legend and ax.get_legend_handles_labels()[0]:
            ax.legend()
        
        # Rotación de etiquetas X
        if config.rotation != 0:
            plt.xticks(rotation=config.rotation)
        
        # Layout ajustado
        if config.tight_layout:
            fig.tight_layout()
        
        # Color de fondo
        fig.patch.set_facecolor(config.background_color)
    
    def _convert_to_base64(self, fig) -> str:
        """Convierte la figura a imagen Base64."""
        buffer = io.BytesIO()
        fig.savefig(buffer, format='png', bbox_inches='tight', 
                   facecolor=fig.get_facecolor(), edgecolor='none')
        buffer.seek(0)
        
        image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        buffer.close()
        
        return image_base64
    
    # === MÉTODOS PARA TIPOS ESPECÍFICOS DE GRÁFICOS ===
    
    def _create_line_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un gráfico de líneas."""
        x_data = df[config.x_column]
        y_data = df[config.y_column] if config.y_column else range(len(x_data))
        
        line_style = config.line_style or '-'
        color = config.color or 'blue'
        marker = config.marker
        
        ax.plot(x_data, y_data, linestyle=line_style, color=color, 
               marker=marker, alpha=config.alpha, linewidth=2)
    
    def _create_bar_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un gráfico de barras."""
        x_data = df[config.x_column]
        y_data = df[config.y_column] if config.y_column else [1] * len(x_data)
        
        color = config.color or 'skyblue'
        
        bars = ax.bar(x_data, y_data, color=color, alpha=config.alpha)
        
        # Añadir valores en las barras si hay pocos datos
        if len(x_data) <= 20:
            for bar, value in zip(bars, y_data):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{value:.1f}' if isinstance(value, float) else str(value),
                       ha='center', va='bottom', fontsize=9)
    
    def _create_scatter_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un gráfico de dispersión."""
        x_data = df[config.x_column]
        y_data = df[config.y_column] if config.y_column else range(len(x_data))
        
        color = config.color or 'red'
        marker = config.marker or 'o'
        
        ax.scatter(x_data, y_data, color=color, marker=marker, 
                  alpha=config.alpha, s=50)
    
    def _create_histogram(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un histograma."""
        data = df[config.x_column]
        
        # Filtrar valores no numéricos
        numeric_data = pd.to_numeric(data, errors='coerce').dropna()
        
        if len(numeric_data) == 0:
            raise ValueError(f"No hay datos numéricos en la columna '{config.x_column}'")
        
        color = config.color or 'green'
        
        ax.hist(numeric_data, bins=config.bins, color=color, 
               alpha=config.alpha, edgecolor='black')
    
    def _create_pie_chart(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un gráfico de pastel."""
        labels = df[config.x_column]
        values = df[config.y_column] if config.y_column else [1] * len(labels)
        
        colors = config.colors or plt.cm.Set3.colors
        
        wedges, texts, autotexts = ax.pie(values, labels=labels, colors=colors,
                                         autopct='%1.1f%%', startangle=90)
        
        # Mejorar legibilidad de texto
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
    
    def _create_area_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un gráfico de área."""
        x_data = df[config.x_column]
        y_data = df[config.y_column] if config.y_column else range(len(x_data))
        
        color = config.color or 'lightblue'
        
        ax.fill_between(x_data, y_data, color=color, alpha=config.alpha)
        ax.plot(x_data, y_data, color='darkblue', linewidth=2)
    
    def _create_box_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un box plot."""
        if config.y_column:
            # Box plot agrupado
            groups = df.groupby(config.x_column)[config.y_column].apply(list)
            data = [group for group in groups]
            labels = groups.index.tolist()
            
            ax.boxplot(data, labels=labels)
        else:
            # Box plot simple
            numeric_data = pd.to_numeric(df[config.x_column], errors='coerce').dropna()
            ax.boxplot(numeric_data)
    
    def _create_heatmap(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un heatmap."""
        # Seleccionar solo columnas numéricas
        numeric_df = df.select_dtypes(include=[np.number])
        
        if numeric_df.empty:
            raise ValueError("No hay columnas numéricas para crear heatmap")
        
        # Calcular matriz de correlación
        corr_matrix = numeric_df.corr()
        
        # Crear heatmap
        im = ax.imshow(corr_matrix, cmap='coolwarm', aspect='auto', vmin=-1, vmax=1)
        
        # Configurar etiquetas
        ax.set_xticks(range(len(corr_matrix.columns)))
        ax.set_yticks(range(len(corr_matrix.columns)))
        ax.set_xticklabels(corr_matrix.columns, rotation=45, ha='right')
        ax.set_yticklabels(corr_matrix.columns)
        
        # Añadir valores en las celdas
        for i in range(len(corr_matrix.columns)):
            for j in range(len(corr_matrix.columns)):
                text = ax.text(j, i, f'{corr_matrix.iloc[i, j]:.2f}',
                             ha="center", va="center", color="black", fontsize=8)
        
        # Añadir colorbar
        plt.colorbar(im, ax=ax, shrink=0.8)
    
    def _create_violin_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un violin plot."""
        if config.y_column and config.group_column:
            # Violin plot agrupado
            groups = df.groupby(config.group_column)[config.y_column].apply(list)
            data = [group for group in groups]
            labels = groups.index.tolist()
            
            parts = ax.violinplot(data, positions=range(1, len(data) + 1))
            ax.set_xticks(range(1, len(labels) + 1))
            ax.set_xticklabels(labels)
            
            # Colorear violines
            color = config.color or 'lightblue'
            for pc in parts['bodies']:
                pc.set_facecolor(color)
                pc.set_alpha(config.alpha)
        else:
            # Violin plot simple
            numeric_data = pd.to_numeric(df[config.x_column], errors='coerce').dropna()
            parts = ax.violinplot([numeric_data])
            
            color = config.color or 'lightblue'
            for pc in parts['bodies']:
                pc.set_facecolor(color)
                pc.set_alpha(config.alpha)
    
    def _create_hexbin_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un hexbin plot para grandes datasets."""
        x_data = pd.to_numeric(df[config.x_column], errors='coerce')
        y_data = pd.to_numeric(df[config.y_column], errors='coerce')
        
        # Filtrar valores NaN
        mask = ~(x_data.isna() | y_data.isna())
        x_clean = x_data[mask]
        y_clean = y_data[mask]
        
        if len(x_clean) == 0:
            raise ValueError("No hay datos numéricos válidos para hexbin plot")
        
        # Crear hexbin plot
        hb = ax.hexbin(x_clean, y_clean, gridsize=30, cmap='Blues', alpha=config.alpha)
        
        # Añadir colorbar
        plt.colorbar(hb, ax=ax, label='Frecuencia')
    
    def _create_step_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un step plot."""
        x_data = df[config.x_column]
        y_data = df[config.y_column] if config.y_column else range(len(x_data))
        
        color = config.color or 'blue'
        
        ax.step(x_data, y_data, where='mid', color=color, 
               alpha=config.alpha, linewidth=2)
    
    def _create_stem_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un stem plot."""
        x_data = df[config.x_column]
        y_data = df[config.y_column] if config.y_column else range(len(x_data))
        
        color = config.color or 'red'
        
        markerline, stemlines, baseline = ax.stem(x_data, y_data)
        markerline.set_markerfacecolor(color)
        markerline.set_alpha(config.alpha)
        stemlines.set_color(color)
        stemlines.set_alpha(config.alpha)
    
    def _create_errorbar_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un errorbar plot."""
        x_data = df[config.x_column]
        y_data = df[config.y_column]
        
        # Obtener errores si se especifica columna de error
        if config.error_column and config.error_column in df.columns:
            yerr = df[config.error_column]
        else:
            # Calcular error estándar si hay datos agrupados
            if len(df) > 1:
                yerr = np.std(y_data) / np.sqrt(len(y_data))
            else:
                yerr = None
        
        color = config.color or 'blue'
        marker = config.marker or 'o'
        
        ax.errorbar(x_data, y_data, yerr=yerr, color=color, 
                   marker=marker, alpha=config.alpha, capsize=5)
    
    def _create_stacked_bar_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un gráfico de barras apiladas."""
        if not config.group_column:
            raise ValueError("Stacked bar plot requiere group_column")
        
        # Pivotar datos para barras apiladas
        pivot_df = df.pivot_table(
            index=config.x_column, 
            columns=config.group_column, 
            values=config.y_column, 
            aggfunc='sum',
            fill_value=0
        )
        
        # Crear barras apiladas
        pivot_df.plot(kind='bar', stacked=True, ax=ax, alpha=config.alpha)
        
        # Rotar etiquetas si es necesario
        if config.rotation != 0:
            ax.tick_params(axis='x', rotation=config.rotation)
    
    def _create_multiline_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea un gráfico de múltiples líneas."""
        if not config.group_column:
            raise ValueError("Multiline plot requiere group_column")
        
        # Agrupar datos por la columna de grupo
        groups = df.groupby(config.group_column)
        
        colors = config.colors or plt.cm.tab10.colors
        
        for i, (name, group) in enumerate(groups):
            color = colors[i % len(colors)]
            x_data = group[config.x_column]
            y_data = group[config.y_column]
            
            ax.plot(x_data, y_data, label=name, color=color, 
                   marker=config.marker, alpha=config.alpha, linewidth=2)
    
    def _create_subplot_plot(self, ax, df: pd.DataFrame, config: PlotConfig) -> None:
        """Crea múltiples subplots."""
        # Esta función maneja la creación de subplots en generate_plot_from_data
        # cuando se detecta plot_type='subplot'
        pass


def create_plot_config_from_json(config_json: str) -> PlotConfig:
    """
    Crea una configuración de gráfico desde JSON.
    
    Args:
        config_json: Configuración en formato JSON
        
    Returns:
        Objeto PlotConfig configurado
    """
    try:
        config_dict = json.loads(config_json)
        
        # Extraer parámetros requeridos
        plot_type = config_dict.get('plot_type')
        x_column = config_dict.get('x_column')
        
        if not plot_type or not x_column:
            raise ValueError("plot_type y x_column son requeridos")
        
        # Crear configuración con valores por defecto
        config = PlotConfig(
            plot_type=plot_type,
            x_column=x_column,
            y_column=config_dict.get('y_column'),
            title=config_dict.get('title'),
            x_label=config_dict.get('x_label'),
            y_label=config_dict.get('y_label'),
            color=config_dict.get('color'),
            colors=config_dict.get('colors'),
            figure_size=tuple(config_dict.get('figure_size', [10, 6])),
            dpi=config_dict.get('dpi', 150),
            grid=config_dict.get('grid', True),
            legend=config_dict.get('legend', True),
            style=config_dict.get('style', 'default'),
            marker=config_dict.get('marker'),
            line_style=config_dict.get('line_style'),
            alpha=config_dict.get('alpha', 1.0),
            bins=config_dict.get('bins', 30),
            rotation=config_dict.get('rotation', 0),
            tight_layout=config_dict.get('tight_layout', True),
            background_color=config_dict.get('background_color', 'white')
        )
        
        # Configuraciones adicionales para gráficos avanzados
        config.subplot_rows = config_dict.get('subplot_rows', 1)
        config.subplot_cols = config_dict.get('subplot_cols', 1)
        config.subplot_configs = config_dict.get('subplot_configs')
        config.error_column = config_dict.get('error_column')
        config.group_column = config_dict.get('group_column')
        config.size_column = config_dict.get('size_column')
        
        viz_logger.debug(f"Configuración de gráfico creada: {plot_type}")
        return config
        
    except json.JSONDecodeError as e:
        raise ValueError(f"JSON de configuración inválido: {e}")
    except Exception as e:
        raise ValueError(f"Error creando configuración: {e}")


# Instancia global del generador de gráficos
plot_generator = PlotGenerator()