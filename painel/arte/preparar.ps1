# Transforma as artes nos arquivos do app. Usa so o .NET do Windows.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$res="$PSScriptRoot/../res/drawable-nodpi"; $s="$PSScriptRoot/../saida"
# O Chrome desenha portal.html e icone.html, com fundo transparente.
$chrome="$env:ProgramFiles/Google/Chrome/Application/chrome.exe"
function Write-Foto($pagina,$saida,$l,$a){
  $f=[IO.Path]::GetFullPath("$s/$saida")
  $u=([Uri][IO.Path]::GetFullPath("$PSScriptRoot/$($pagina.Split('#')[0])")).AbsoluteUri
  if($pagina.Contains('#')){$u+='#'+$pagina.Split('#')[1]}
  Start-Process $chrome -Wait -WindowStyle Hidden -ArgumentList '--headless=new','--disable-gpu','--default-background-color=00000000',"--window-size=$l,$a","--screenshot=`"$f`"","`"$u`""
}
function Copy-Parte($de,$para,$l,$a){
  $i=[Drawing.Bitmap]::FromFile([IO.Path]::GetFullPath("$s/$de")); $b=$i.Clone((New-Object Drawing.Rectangle 0,0,$l,$a),$i.PixelFormat)
  $b.Save([IO.Path]::GetFullPath($para),[Drawing.Imaging.ImageFormat]::Png); $b.Dispose(); $i.Dispose()
}
Write-Foto 'portal.html#base' 'base.png' 1935 960; Copy-Parte 'base.png' "$res/portal_base.png" 1935 960
Write-Foto 'portal.html#tampa' 'tampa.png' 1935 960; Copy-Parte 'tampa.png' "$res/portal_tampa.png" 150 150
Write-Foto 'icone.html' 'i_tudo.png' 500 500; Copy-Parte 'i_tudo.png' "$res/icone_fundo.png" 432 432
# Fundo 16:9 (ChatGPT), um pouco escurecido para o texto claro ler bem.
$i=[Drawing.Image]::FromFile("$PSScriptRoot/fundo.png")
$b=New-Object Drawing.Bitmap 1920,1080; $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'
$alto=[int]($i.Height*1920/$i.Width)
$g.DrawImage($i,0,[int]((1080-$alto)/2),1920,$alto)
$g.FillRectangle((New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb(70,5,7,12))),0,0,1920,1080)
$jpg=[Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$q=New-Object Drawing.Imaging.EncoderParameters 1
$q.Param[0]=New-Object Drawing.Imaging.EncoderParameter ([Drawing.Imaging.Encoder]::Quality),([long]90)
$b.Save("$res/fundo.jpg",$jpg,$q); $g.Dispose(); $b.Dispose(); $i.Dispose()
# Previa: redonda, quadrada e no tamanho pequeno.
$i=[Drawing.Image]::FromFile("$s/i_tudo.png"); $b=New-Object Drawing.Bitmap 760,300; $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $g.Clear([Drawing.Color]::FromArgb(24,26,32))
$o=New-Object Drawing.Rectangle 72,72,288,288
$c=New-Object Drawing.Drawing2D.GraphicsPath; $c.AddEllipse(6,6,288,288); $g.SetClip($c); $g.DrawImage($i,(New-Object Drawing.Rectangle 6,6,288,288),$o,'Pixel'); $g.ResetClip()
$g.DrawImage($i,(New-Object Drawing.Rectangle 320,6,288,288),$o,'Pixel'); $g.DrawImage($i,(New-Object Drawing.Rectangle 640,40,96,96),$o,'Pixel'); $g.DrawImage($i,(New-Object Drawing.Rectangle 664,180,48,48),$o,'Pixel')
$b.Save("$s/previa-icone.png"); $g.Dispose(); $b.Dispose(); $i.Dispose()
# Icone redondo para o README.
$i=[Drawing.Image]::FromFile("$s/i_tudo.png"); $b=New-Object Drawing.Bitmap 192,192; $g=[Drawing.Graphics]::FromImage($b); $g.InterpolationMode='HighQualityBicubic'; $g.SmoothingMode='AntiAlias'
$c=New-Object Drawing.Drawing2D.GraphicsPath; $d=84; $c.AddArc(0,0,$d,$d,180,90); $c.AddArc(191-$d,0,$d,$d,270,90); $c.AddArc(191-$d,191-$d,$d,$d,0,90); $c.AddArc(0,191-$d,$d,$d,90,90); $c.CloseFigure()
$g.SetClip($c); $g.DrawImage($i,(New-Object Drawing.Rectangle 0,0,192,192),$o,'Pixel'); $b.Save("$PSScriptRoot/icone-pequeno.png"); $g.Dispose(); $b.Dispose(); $i.Dispose()
