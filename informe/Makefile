texfile = Entrega2
bibfile = Referencias.bib

# En Windows (PowerShell/cmd) no existen rm ni el script dvipdf (necesita sh).
# Se usan del y el mismo pipeline que dvipdf (dvips | gs).
ifeq ($(OS),Windows_NT)
  RM = cmd /C del /Q /F
  DVIPDF = dvips -Ppdf -q -f $(texfile).dvi | gswin64c -q -P- -dSAFER -dNOPAUSE -dBATCH -sDEVICE=pdfwrite -sOutputFile=$(texfile).pdf -
else
  RM = rm -f
  # dvips | ps2pdf equivale a dvipdf, que no viene instalado en todas las distribuciones
  DVIPDF = dvips -Ppdf -q -f $(texfile).dvi | ps2pdf - $(texfile).pdf
endif

documento: $(texfile).tex $(bibfile)
	latex $(texfile).tex
	bibtex $(texfile).aux
	bibtex $(texfile).aux
	latex $(texfile).tex
	latex $(texfile).tex
	$(DVIPDF)

clean:
	-$(RM) *~ $(texfile).aux $(texfile).bbl $(texfile).blg $(texfile).dvi $(texfile).log $(texfile).out $(texfile).spl $(texfile).pdf $(texfile).tex.backup $(bibfile).backup
