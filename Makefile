PYTHON ?= python3
DESKS := 0 1
PRGS := $(foreach i,$(DESKS),build/flag-$(i).prg build/raster-$(i).prg)

.PHONY: all test vice budget
all: $(PRGS)

build/flag-%.prg: firmware/probe.s firmware/c64.cfg
	mkdir -p build
	ca65 -D DESK=$* -o $@.o $<
	ld65 -C firmware/c64.cfg -o $@ $@.o

build/raster-%.prg: firmware/probe.s firmware/c64.cfg
	mkdir -p build
	ca65 -D DESK=$* -D RASTER=1 -o $@.o $<
	ld65 -C firmware/c64.cfg -o $@ $@.o

test:
	"$(PYTHON)" -m unittest discover -s tests -v

vice: all
	"$(PYTHON)" tools/vice.py

budget:
	"$(PYTHON)" tools/budget.py

.PHONY: cpu
cpu: all
	"$(PYTHON)" -c "import py65"
	"$(PYTHON)" -m unittest discover -s tests -v
