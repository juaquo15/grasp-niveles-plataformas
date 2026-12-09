texfile = presentacion

$(texfile).pdf: $(texfile).tex figuras/*.png
	pdflatex -interaction=nonstopmode $(texfile).tex
	pdflatex -interaction=nonstopmode $(texfile).tex

clean:
	rm -f $(texfile).aux $(texfile).log $(texfile).nav $(texfile).out $(texfile).snm $(texfile).toc $(texfile).vrb

.PHONY: clean
