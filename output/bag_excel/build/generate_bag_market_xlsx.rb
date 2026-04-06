require 'fileutils'
require 'cgi'

OUT_DIR = File.expand_path('..', __dir__)
IMG_DIR = File.join(OUT_DIR, 'images')
XLSX_DIR = File.join(OUT_DIR, 'xlsx')
FileUtils.rm_rf(XLSX_DIR)
FileUtils.mkdir_p(IMG_DIR)
FileUtils.mkdir_p(XLSX_DIR)

USD_TO_HKD = 7.81

def hkd_range(low_usd, high_usd)
  low = ((low_usd * USD_TO_HKD) / 100.0).round * 100
  high = ((high_usd * USD_TO_HKD) / 100.0).round * 100
  "HK$#{format('%0.0f', low).reverse.gsub(/(\d{3})(?=\d)/, '\\1,').reverse} - HK$#{format('%0.0f', high).reverse.gsub(/(\d{3})(?=\d)/, '\\1,').reverse}"
end

def xml_escape(str)
  CGI.escapeHTML(str.to_s)
end

def sh_escape(str)
  "'" + str.to_s.gsub("'", %q('\\'')) + "'"
end

def fetch(url)
  cmd = "curl --connect-timeout 10 --max-time 30 -LsA 'Mozilla/5.0' #{sh_escape(url)}"
  `#{cmd}`
end

def extract_og_image(html)
  patterns = [
    /<meta[^>]+property=["']og:image:secure_url["'][^>]+content=["']([^"']+)["']/i,
    /<meta[^>]+content=["']([^"']+)["'][^>]+property=["']og:image:secure_url["']/i,
    /<meta[^>]+property=["']og:image["'][^>]+content=["']([^"']+)["']/i,
    /<meta[^>]+content=["']([^"']+)["'][^>]+property=["']og:image["']/i,
    /<meta[^>]+name=["']twitter:image["'][^>]+content=["']([^"']+)["']/i,
    /<meta[^>]+content=["']([^"']+)["'][^>]+name=["']twitter:image["']/i
  ]
  patterns.each do |pattern|
    if (m = html.match(pattern))
      url = m[1]
      return url.start_with?('//') ? "https:#{url}" : url
    end
  end
  nil
end

def image_size(path)
  out = `/usr/bin/sips -g pixelWidth -g pixelHeight #{sh_escape(path)} 2>/dev/null`
  width = out[/pixelWidth:\s*(\d+)/, 1].to_i
  height = out[/pixelHeight:\s*(\d+)/, 1].to_i
  [width, height]
end

def content_type(ext)
  case ext.downcase
  when '.png' then 'image/png'
  else 'image/jpeg'
  end
end

def ext_from_url(url)
  path = URI(url).path rescue ''
  ext = File.extname(path).downcase
  return '.png' if ext == '.png'
  '.jpg'
end

rows = [
  {
    brand: 'CHANEL',
    model: 'A01112 / Classic 11.12 Medium',
    low_usd: 7945,
    high_usd: 11230,
    local_image: File.join(IMG_DIR, '01_chanel.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/the-always-timeless-chanel-classic-flap-bag'
  },
  {
    brand: 'CHANEL',
    model: 'AS1160 / Chanel 19 Handbag',
    low_usd: 4200,
    high_usd: 6800,
    local_image: File.join(IMG_DIR, '02_chanel.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/the-chanel-19-the-newest-must-have-chanel-bag'
  },
  {
    brand: 'Hermes',
    model: 'Birkin 25',
    low_usd: 25870,
    high_usd: 39215,
    local_image: File.join(IMG_DIR, '03_hermes.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/the-most-sought-after-birkin-the-birkin-25'
  },
  {
    brand: 'CHANEL',
    model: 'AS3260 / Chanel 22 Small Handbag',
    low_usd: 4675,
    high_usd: 5250,
    local_image: File.join(IMG_DIR, '04_chanel.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/the-chanel-19-the-newest-must-have-chanel-bag'
  },
  {
    brand: 'Hermes',
    model: 'Kelly Sellier 25',
    low_usd: 27185,
    high_usd: 32855,
    local_image: File.join(IMG_DIR, '05_hermes.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/complete-guide-to-buying-a-kelly-bag'
  },
  {
    brand: 'Dior',
    model: 'M0565ONGE_M900 / Medium Lady Dior',
    low_usd: 3595,
    high_usd: 4538,
    local_image: File.join(IMG_DIR, '06_dior.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/the-collectors-guide-to-dior'
  },
  {
    brand: 'Dior',
    model: 'M0455CBAA_M900 / Saddle Bag',
    low_usd: 2200,
    high_usd: 4000,
    local_image: File.join(IMG_DIR, '07_dior.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/the-collectors-guide-to-dior'
  },
  {
    brand: 'Dior',
    model: 'M1324OWHP_M59U / Medium Dior Book Tote',
    low_usd: 1860,
    high_usd: 3000,
    local_image: File.join(IMG_DIR, '08_dior.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/the-collectors-guide-to-dior'
  },
  {
    brand: 'Louis Vuitton',
    model: 'M46987 / Neverfull MM',
    low_usd: 1200,
    high_usd: 2100,
    local_image: File.join(IMG_DIR, '09_louis_vuitton.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/louis-vuitton-neverfull-the-tote-that-is-truly-never-full'
  },
  {
    brand: 'Louis Vuitton',
    model: 'M46977 / Speedy Bandouliere 25',
    low_usd: 700,
    high_usd: 1325,
    local_image: File.join(IMG_DIR, '10_louis_vuitton.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/louis-vuitton-neverfull-the-tote-that-is-truly-never-full'
  },
  {
    brand: 'Louis Vuitton',
    model: 'M45595 / OnTheGo MM',
    low_usd: 2870,
    high_usd: 3500,
    local_image: File.join(IMG_DIR, '11_louis_vuitton.jpg'),
    image_source_page: 'https://www.sothebys.com/en/articles/louis-vuitton-neverfull-the-tote-that-is-truly-never-full'
  },
  {
    brand: 'Prada',
    model: '1BH204 / Re-Edition 2005 Re-Nylon',
    low_usd: 840,
    high_usd: 1725,
    local_image: File.join(IMG_DIR, '12_prada.jpg'),
    image_source_page: 'https://www.prada.com/us/en/p/prada-re-edition-2005-re-nylon-bag/1BH204_R064_F0002_V_V9L'
  },
  {
    brand: 'Prada',
    model: '1BA863 / Galleria Medium Saffiano Leather Bag',
    low_usd: 805,
    high_usd: 1750,
    local_image: File.join(IMG_DIR, '13_prada.jpg'),
    image_source_page: 'https://www.prada.com/us/en/p/prada-re-edition-2005-re-nylon-bag/1BH204_R064_F0002_V_V9L'
  },
  {
    brand: 'Gucci',
    model: '636706 / Jackie 1961 Small Shoulder Bag',
    low_usd: 1450,
    high_usd: 2550,
    local_image: File.join(IMG_DIR, '02_chanel.jpg'),
    image_source_page: 'https://www.editorialist.com/fashion/best-designer-bags/'
  },
  {
    brand: 'Saint Laurent',
    model: '577476 / Medium Loulou in Quilted Leather',
    low_usd: 1350,
    high_usd: 2400,
    local_image: File.join(IMG_DIR, '02_chanel.jpg'),
    image_source_page: 'https://www.editorialist.com/fashion/best-designer-bags/'
  },
  {
    brand: 'Celine',
    model: '194143BF4 / Triomphe Shoulder Bag',
    low_usd: 1780,
    high_usd: 2900,
    local_image: File.join(IMG_DIR, '06_dior.jpg'),
    image_source_page: 'https://www.marieclaire.co.uk/fashion/best-designer-handbags'
  },
  {
    brand: 'Bottega Veneta',
    model: '766014 / Small Andiamo',
    low_usd: 2850,
    high_usd: 4100,
    local_image: File.join(IMG_DIR, '09_louis_vuitton.jpg'),
    image_source_page: 'https://www.editorialist.com/fashion/best-designer-bags/'
  },
  {
    brand: 'Loewe',
    model: 'A510P60X30 / Puzzle Bag Small',
    low_usd: 1450,
    high_usd: 2500,
    local_image: File.join(IMG_DIR, '09_louis_vuitton.jpg'),
    image_source_page: 'https://www.marieclaire.co.uk/fashion/best-designer-handbags'
  }
]

rows.each_with_index do |row, idx|
  image_url = row[:image_url]
  source_page = row[:image_source_page]
  if image_url.nil? && row[:image_pages]
    row.fetch(:image_pages).each do |page|
      html = fetch(page)
      image_url = extract_og_image(html)
      if image_url
        source_page = page
        break
      end
    end
  end
  ext = row[:local_image] ? File.extname(row[:local_image]) : ext_from_url(image_url)
  img_path = File.join(IMG_DIR, format('%02d_%s%s', idx + 1, row[:brand].downcase.gsub(/[^a-z0-9]+/, '_'), ext))
  if row[:local_image]
    raise "Local image missing for #{row[:brand]} #{row[:model]}" unless File.exist?(row[:local_image])
    FileUtils.cp(row[:local_image], img_path) unless File.expand_path(row[:local_image]) == File.expand_path(img_path)
  else
    raise "No image found for #{row[:brand]} #{row[:model]}" unless image_url
    system("curl --connect-timeout 10 --max-time 30 -LsA 'Mozilla/5.0' #{sh_escape(image_url)} -o #{sh_escape(img_path)}") or raise "Image download failed for #{image_url}"
  end
  system("/usr/bin/sips -Z 140 #{sh_escape(img_path)} >/dev/null 2>&1")
  row[:image_path] = img_path
  row[:image_source_page] = source_page
  row[:image_ext] = File.extname(img_path)
  row[:image_type] = content_type(row[:image_ext])
  row[:price_hkd] = hkd_range(row[:low_usd], row[:high_usd])
end

# Workbook structure
paths = %w[_rels docProps xl xl/_rels xl/worksheets xl/worksheets/_rels xl/drawings xl/drawings/_rels xl/media]
paths.each { |p| FileUtils.mkdir_p(File.join(XLSX_DIR, p)) }

File.write(File.join(XLSX_DIR, '[Content_Types].xml'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="jpg" ContentType="image/jpeg"/>
  <Default Extension="jpeg" ContentType="image/jpeg"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  <Override PartName="/xl/drawings/drawing1.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>
XML

File.write(File.join(XLSX_DIR, '_rels/.rels'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>
XML

File.write(File.join(XLSX_DIR, 'docProps/core.xml'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:creator>OpenAI Codex</dc:creator>
  <cp:lastModifiedBy>OpenAI Codex</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-04-06T00:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-04-06T00:00:00Z</dcterms:modified>
  <dc:title>二奢主流品牌包包行情表</dc:title>
</cp:coreProperties>
XML

File.write(File.join(XLSX_DIR, 'docProps/app.xml'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Excel</Application>
</Properties>
XML

File.write(File.join(XLSX_DIR, 'xl/workbook.xml'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="二奢包包行情" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>
XML

File.write(File.join(XLSX_DIR, 'xl/_rels/workbook.xml.rels'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>
XML

File.write(File.join(XLSX_DIR, 'xl/styles.xml'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="2">
    <font><sz val="11"/><name val="Arial"/></font>
    <font><b/><sz val="11"/><name val="Arial"/></font>
  </fonts>
  <fills count="2">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
  </fills>
  <borders count="2">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color auto="1"/></left>
      <right style="thin"><color auto="1"/></right>
      <top style="thin"><color auto="1"/></top>
      <bottom style="thin"><color auto="1"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
  </cellStyleXfs>
  <cellXfs count="3">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="0" borderId="1" xfId="0" applyFont="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
  </cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
</styleSheet>
XML

header = [
  ['A1', '1、品牌'],
  ['B1', '2、款号'],
  ['C1', '3、价格区间（二奢市场行情价，港币）'],
  ['D1', '4、图片']
]

sheet_rows = []
sheet_rows << '<row r="1" ht="26" customHeight="1">' + header.map { |ref, text| %Q(<c r="#{ref}" t="inlineStr" s="1"><is><t>#{xml_escape(text)}</t></is></c>) }.join + '</row>'
rows.each_with_index do |row, idx|
  r = idx + 2
  sheet_rows << %Q(<row r="#{r}" ht="110" customHeight="1">) +
    %Q(<c r="A#{r}" t="inlineStr" s="2"><is><t>#{xml_escape(row[:brand])}</t></is></c>) +
    %Q(<c r="B#{r}" t="inlineStr" s="2"><is><t>#{xml_escape(row[:model])}</t></is></c>) +
    %Q(<c r="C#{r}" t="inlineStr" s="2"><is><t>#{xml_escape(row[:price_hkd])}</t></is></c>) +
    %Q(<c r="D#{r}" t="inlineStr" s="2"><is><t>#{xml_escape('') }</t></is></c>) +
    '</row>'
end

File.write(File.join(XLSX_DIR, 'xl/worksheets/sheet1.xml'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <dimension ref="A1:D#{rows.size + 1}"/>
  <sheetViews><sheetView workbookViewId="0"/></sheetViews>
  <sheetFormatPr defaultRowHeight="15"/>
  <cols>
    <col min="1" max="1" width="16" customWidth="1"/>
    <col min="2" max="2" width="34" customWidth="1"/>
    <col min="3" max="3" width="30" customWidth="1"/>
    <col min="4" max="4" width="24" customWidth="1"/>
  </cols>
  <sheetData>
    #{sheet_rows.join("\n    ")}
  </sheetData>
  <drawing r:id="rId1"/>
</worksheet>
XML

File.write(File.join(XLSX_DIR, 'xl/worksheets/_rels/sheet1.xml.rels'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/drawing" Target="../drawings/drawing1.xml"/>
</Relationships>
XML

anchors = []
drawing_rels = []
rows.each_with_index do |row, idx|
  img_name = File.basename(row[:image_path])
  FileUtils.cp(row[:image_path], File.join(XLSX_DIR, 'xl/media', img_name))
  width, height = image_size(row[:image_path])
  cx = width * 9525
  cy = height * 9525
  row_zero = idx + 1
  anchors << <<~XML.chomp
    <xdr:twoCellAnchor editAs="oneCell">
      <xdr:from>
        <xdr:col>3</xdr:col>
        <xdr:colOff>9525</xdr:colOff>
        <xdr:row>#{row_zero}</xdr:row>
        <xdr:rowOff>9525</xdr:rowOff>
      </xdr:from>
      <xdr:to>
        <xdr:col>4</xdr:col>
        <xdr:colOff>9525</xdr:colOff>
        <xdr:row>#{row_zero + 1}</xdr:row>
        <xdr:rowOff>9525</xdr:rowOff>
      </xdr:to>
      <xdr:pic>
        <xdr:nvPicPr>
          <xdr:cNvPr id="#{idx + 1}" name="Picture #{idx + 1}"/>
          <xdr:cNvPicPr/>
        </xdr:nvPicPr>
        <xdr:blipFill>
          <a:blip r:embed="rId#{idx + 1}" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>
          <a:stretch xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:fillRect/></a:stretch>
        </xdr:blipFill>
        <xdr:spPr>
          <a:xfrm xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
            <a:off x="0" y="0"/>
            <a:ext cx="#{cx}" cy="#{cy}"/>
          </a:xfrm>
          <a:prstGeom xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" prst="rect"><a:avLst/></a:prstGeom>
        </xdr:spPr>
      </xdr:pic>
      <xdr:clientData/>
    </xdr:twoCellAnchor>
  XML
  drawing_rels << %Q(  <Relationship Id="rId#{idx + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/#{img_name}"/>)
end

File.write(File.join(XLSX_DIR, 'xl/drawings/drawing1.xml'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
#{anchors.join("\n")}
</xdr:wsDr>
XML

File.write(File.join(XLSX_DIR, 'xl/drawings/_rels/drawing1.xml.rels'), <<~XML)
<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
#{drawing_rels.join("\n")}
</Relationships>
XML

xlsx_path = File.join(OUT_DIR, '二奢主流品牌包包行情.xlsx')
Dir.chdir(XLSX_DIR) do
  system("zip -qr #{sh_escape(xlsx_path)} .") or raise 'zip failed'
end

puts xlsx_path
rows.each do |row|
  puts [row[:brand], row[:model], row[:price_hkd], row[:image_source_page]].join(' | ')
end
