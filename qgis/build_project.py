"""Run with the Python bundled with QGIS (or from QGIS's Python console)."""
from pathlib import Path
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from qgis.core import (QgsApplication,QgsProject,QgsVectorLayer,QgsCoordinateReferenceSystem,QgsCategorizedSymbolRenderer,QgsRendererCategory,QgsMarkerSymbol,QgsLineSymbol,QgsFillSymbol,QgsPrintLayout,QgsLayoutItemPage,QgsLayoutItemMap,QgsLayoutItemLabel,QgsLayoutPoint,QgsLayoutSize,QgsLayoutExporter,QgsMapSettings,QgsMapRendererParallelJob,Qgis,QgsReferencedRectangle)
from qgis.PyQt.QtGui import QColor,QFont
from qgis.PyQt.QtCore import QSize

ROOT=Path(__file__).resolve().parents[1]
app=QgsApplication([],False);app.initQgis()
project=QgsProject.instance();project.setFileName(str(ROOT/'qgis/selangor_grid.qgz'));project.setCrs(QgsCoordinateReferenceSystem('EPSG:3168'))
project.setTitle('Selangor Grid Flood Exposure Monitor — OSM proxy / public JPS')
project.setFilePathStorage(Qgis.FilePathType.Relative)
gpkg=ROOT/'data/processed/selangor_grid.gpkg';layers={}
colors={'Low':'#348d80','Medium':'#c6972b','High':'#c64d3e','Unverified':'#7a8794','normal':'#348d80','alert':'#c6972b','warning':'#e58431','danger':'#c64d3e','unknown':'#7a8794'}
for name,title in [('state','Selangor study boundary'),('susceptibility','Terrain screening — 100 m'),('districts','District exposure summary'),('rivers','OSM waterways'),('lines','OSM grid line segments'),('footprints','OSM substation footprints'),('towers','OSM power towers'),('substations','Substations — exposure'),('stations','JPS river stations')]:
    layer=QgsVectorLayer(f'{gpkg}|layername={name}',title,'ogr')
    if not layer.isValid():raise RuntimeError(f'Invalid layer: {name}')
    project.addMapLayer(layer);layers[name]=layer
    if name in ['substations','stations']:
        field='exposure_class' if name=='substations' else 'status';keys=['Low','Medium','High','Unverified'] if name=='substations' else ['normal','alert','warning','danger','unknown']
        cats=[QgsRendererCategory(k,QgsMarkerSymbol.createSimple({'name':'diamond' if name=='stations' else 'circle','color':colors[k],'outline_color':'white','outline_width':'0.25','size':'3.2' if name=='stations' else '2.3'}),k) for k in keys]
        layer.setRenderer(QgsCategorizedSymbolRenderer(field,cats))
    elif name=='susceptibility':
        layer.setRenderer(QgsCategorizedSymbolRenderer('class',[QgsRendererCategory(k,QgsFillSymbol.createSimple({'color':colors[k],'outline_style':'no'}),k) for k in ['Low','Medium','High']]))
        layer.setOpacity(.28)
    elif name=='lines':
        from qgis.core import QgsRuleBasedRenderer
        root_rule=QgsRuleBasedRenderer.Rule(None)
        for label,expression,color,width in [('Unknown voltage','"voltage_kv" IS NULL','#8d9aa6','.25'),('<33 kV','"voltage_kv" < 33','#92a7b8','.25'),('33 to <132 kV','"voltage_kv" >= 33 AND "voltage_kv" < 132','#678eae','.45'),('>=132 kV','"voltage_kv" >= 132','#294c70','.7')]:
            rule=QgsRuleBasedRenderer.Rule(QgsLineSymbol.createSimple({'line_color':color,'line_width':width}));rule.setFilterExpression(expression);rule.setLabel(label);root_rule.appendChild(rule)
        layer.setRenderer(QgsRuleBasedRenderer(root_rule))
    elif name=='rivers':layer.renderer().setSymbol(QgsLineSymbol.createSimple({'line_color':'#61a7c3','line_width':'.3'}))
    elif name in ['districts','state']:layer.renderer().setSymbol(QgsFillSymbol.createSimple({'color':'255,255,255,0','outline_color':'#283e59','outline_width':'.35'}))
    elif name=='footprints':layer.renderer().setSymbol(QgsFillSymbol.createSimple({'color':'#526d81','outline_color':'#283e59'}))
    elif name=='towers':layer.renderer().setSymbol(QgsMarkerSymbol.createSimple({'name':'cross','color':'#6a7f91','size':'1.4'}))
    layer.setAbstract('Public-data portfolio screening. OSM assets are proxies, not an official TNB inventory. See docs/methodology.md and docs/data_feasibility.md.')
    layer.triggerRepaint()
root=project.layerTreeRoot()
for name in ['towers','footprints']:root.findLayer(layers[name].id()).setItemVisibilityChecked(False)
extent=layers['districts'].extent();extent.scale(1.06)
project.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(extent,project.crs()))
layout=QgsPrintLayout(project);layout.initializeDefaults();layout.setName('Portfolio overview');layout.pageCollection().pages()[0].setPageSize('A4',QgsLayoutItemPage.Landscape)
item=QgsLayoutItemMap(layout);layout.addLayoutItem(item);item.attemptMove(QgsLayoutPoint(8,25));item.attemptResize(QgsLayoutSize(280,170));item.setCrs(project.crs());item.setLayers([layers[x] for x in ['stations','substations','lines','rivers','districts','susceptibility']]);item.zoomToExtent(extent)
label=QgsLayoutItemLabel(layout);label.setText('SELANGOR GRID / Flood exposure screening\nOSM assets · Public JPS river readings · Copernicus terrain / Not an official warning system');label.setFont(QFont('Segoe UI',11));layout.addLayoutItem(label);label.attemptMove(QgsLayoutPoint(9,6));label.adjustSizeToText();project.layoutManager().addLayout(layout)
if not project.write():raise RuntimeError('QGIS project write failed')
settings=QgsMapSettings();settings.setLayers([layers[x] for x in ['stations','substations','lines','rivers','districts','susceptibility']]);settings.setDestinationCrs(project.crs());settings.setExtent(extent);settings.setOutputSize(QSize(1600,1100));settings.setBackgroundColor(QColor('#edf2f4'))
job=QgsMapRendererParallelJob(settings);job.start();job.waitForFinished();job.renderedImage().save(str(ROOT/'docs/qgis_overview.png'))
print('Saved valid QGIS project',project.fileName(), 'layers',len(project.mapLayers()))
# Let process teardown dispose QGIS providers after project objects are released.
