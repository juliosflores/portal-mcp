# Transforma as artes originais (ChatGPT) nos arquivos leves do app. Usa so o .NET do Windows.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$res="$PSScriptRoot/../res"
function New-Tela($l,$a){ $b=New-Object Drawing.Bitmap $l,$a; $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $g.PixelOffsetMode='HighQuality'; return $b,$g }
# Fundo 16:9 escurecido, para o texto claro ler bem por cima.
$i=[Drawing.Image]::FromFile("$PSScriptRoot/fundo.png")
$b,$g=New-Tela 1920 1080
$alto=[int]($i.Height*1920/$i.Width)
$g.DrawImage($i,0,[int]((1080-$alto)/2),1920,$alto)
$g.FillRectangle((New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(115,9,20,36))),0,0,1920,1080)
$jpg=[Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$q=New-Object Drawing.Imaging.EncoderParameters 1
$q.Param[0]=New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality),([long]86)
$b.Save("$res/drawable-nodpi/fundo.jpg",$jpg,$q); $g.Dispose(); $b.Dispose(); $i.Dispose()
# Icone adaptavel: desenho dentro da area segura e borda que some na cor do fundo.
$i=[Drawing.Image]::FromFile("$PSScriptRoot/icone.png")
$lado=324; $m=(432-$lado)/2; $suave=36
$b,$g=New-Tela 432 432
$g.DrawImage($i,$m,$m,$lado,$lado); $g.Dispose()
for($y=0;$y -lt 432;$y++){ for($x=0;$x -lt 432;$x++){
  $d=[Math]::Min([Math]::Min($x-$m,$y-$m),[Math]::Min(431-$m-$x,431-$m-$y))
  if($d -lt $suave){ $c=$b.GetPixel($x,$y); $f=[Math]::Max(0,$d)/$suave
    $b.SetPixel($x,$y,[Drawing.Color]::FromArgb([int]($c.A*$f),$c.R,$c.G,$c.B)) } } }
$b.Save("$res/drawable-nodpi/icone_frente.png",[Drawing.Imaging.ImageFormat]::Png)
# Previa redonda, so para conferir.
$p,$g=New-Tela 288 288
$cam=New-Object Drawing.Drawing2D.GraphicsPath; $cam.AddEllipse(0,0,288,288); $g.SetClip($cam)
$g.Clear([Drawing.Color]::FromArgb(0,13,77)); $g.DrawImage($b,-72,-72,432,432)
$p.Save("$PSScriptRoot/../saida/previa-icone.png"); $g.Dispose(); $p.Dispose(); $b.Dispose(); $i.Dispose()
