# FPGA variables
PROJECT = fpga/chua_top
SOURCES = src/chua_pkg.sv src/chua_diode.sv src/integrator_v1.sv src/integrator_v2.sv src/chua_top.sv
ICEBREAKER_DEVICE = up5k
ICEBREAKER_PIN_DEF = fpga/icebreaker.pcf
ICEBREAKER_PACKAGE = sg48
SEED = 1

# COCOTB variables
export COCOTB_REDUCED_LOG_FMT = 1
export PYTHONPATH := test:$(PYTHONPATH)
export LIBPYTHON_LOC = $(shell cocotb-config --libpython)
VPI_FLAGS = -M $$(cocotb-config --prefix)/cocotb/libs -m libcocotbvpi_icarus

all: test_chua_diode integrator_v1_test integrator_v2_test chua_top_test

# ==============================================================================
# Cocotb Simulation Targets
# ==============================================================================
SOURCES = src/chua_diode.v src/integrator_v1.v src/integrator_v2.v src/chua_top.v

test_chua_diode:
	rm -rf sim_build/ && mkdir -p sim_build/
	iverilog -Isrc -o sim_build/sim.vvp -s chua_diode src/chua_diode.v
	MODULE=test_chua_diode vvp $(VPI_FLAGS) sim_build/sim.vvp
	! grep failure results.xml

integrator_v1_test:
	rm -rf sim_build/ && mkdir -p sim_build/
	iverilog -Isrc -o sim_build/sim.vvp -s integrator_v1 src/integrator_v1.v
	MODULE=integrator_v1_test vvp $(VPI_FLAGS) sim_build/sim.vvp
	! grep failure results.xml

integrator_v2_test:
	rm -rf sim_build/ && mkdir -p sim_build/
	iverilog -Isrc -o sim_build/sim.vvp -s integrator_v2 src/integrator_v2.v
	MODULE=integrator_v2_test vvp $(VPI_FLAGS) sim_build/sim.vvp
	! grep failure results.xml

chua_top_test:
	rm -rf sim_build/ && mkdir -p sim_build/
	iverilog -Isrc -o sim_build/sim.vvp -s chua_top $(SOURCES)
	MODULE=chua_top_test vvp $(VPI_FLAGS) sim_build/sim.vvp
	! grep failure results.xml
# ==============================================================================
# Waveform & FPGA Recipes
# ==============================================================================
show_%: %.vcd %.gtkw
	gtkwave $^

show_synth_%: src/%.sv
	yosys -p "read_verilog -sv src/chua_pkg.sv $<; proc; opt; show -colors 2 -width -signed"

%.json: $(SOURCES)
	yosys -l fpga/yosys.log -p 'read_verilog -sv $(SOURCES); synth_ice40 -top chua_top -json $(PROJECT).json'

%.asc: %.json $(ICEBREAKER_PIN_DEF)
	nextpnr-ice40 -l fpga/nextpnr.log --seed $(SEED) --freq 20 --package $(ICEBREAKER_PACKAGE) --$(ICEBREAKER_DEVICE) --asc $@ --pcf $(ICEBREAKER_PIN_DEF) --json $<

%.bin: %.asc
	icepack $< $@

prog: $(PROJECT).bin
	iceprog $<

# ==============================================================================
# General Recipes
# ==============================================================================
lint:
	verible-verilog-lint src/*.sv --rules_config verible.rules

clean:
	rm -rf *.vcd sim_build results.xml chua_trajectory.csv fpga/*.log fpga/*.bin test/__pycache__

.PHONY: all lint clean prog integrator_v1_test integrator_v2_test chua_top_test