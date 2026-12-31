CROSS_COMPILE ?= arm-linux-gnueabihf-
LIBROOT ?= $(BOARD_SYSROOT)
ARM = -O2 -mcpu=cortex-a53 -mfpu=neon-fp-armv8 -mfloat-abi=hard -I$(BOARD_SYSROOT)/usr/include
LINK = -L$(LIBROOT)/usr/lib -Wl,-rpath-link,$(LIBROOT)/usr/lib:$(LIBROOT)/lib
.PHONY: test cabinet image compact fixed
.DEFAULT_GOAL := test

image:
	python3 build-image.py

compact:
	python3 build-image.py --compact

fixed:
	python3 build-image.py --fixed

build/first-boot: src/first-boot.c src/expand.c src/expand.h Makefile
	test -n "$(BOARD_SYSROOT)" && test -n "$(LIBROOT)"
	mkdir -p build
	$(CROSS_COMPILE)gcc -Wall -Wextra $(ARM) src/first-boot.c src/expand.c $(LINK) -lSDL2 -lSDL2_ttf -o $@
	$(CROSS_COMPILE)strip $@

test: build/selector
	python3 tests/catalog.py
	python3 tests/controls.py
	python3 tests/grid.py
	python3 tests/launch.py
	python3 tests/demo.py
	python3 tests/volume.py
	python3 tests/copier.py
	python3 tests/recompress.py
	python3 tests/naomi.py
	python3 tests/flycast.py
	python3 tests/flycast_strips.py
	python3 tests/jit.py
	python3 tests/shaders.py
	python3 tests/n64.py
	python3 tests/texture_rows.py
	python3 tests/arcade.py
	python3 tests/check_arcade.py
	python3 tests/mame2003_racing.py
	python3 tests/fbneo_render.py
	python3 tests/steering.py
	python3 tests/notice.py
	python3 tests/storage.py
	bash -n sources/build-core.sh
	bash -n sources/build-ppsspp.sh
	bash -n sources/build-retroarch.sh
	@for f in SYSTEM/sdcard_update.sh SYSTEM/sdl/*.sh; do sh -n "$$f" || exit 1; done
	bash -n build-flycast.sh

build/json.hpp:
	mkdir -p build
	curl -fsSL https://raw.githubusercontent.com/nlohmann/json/v3.11.3/single_include/nlohmann/json.hpp -o $@.tmp
	printf '%s  %s\n' 9bea4c8066ef4a1c206b2be5a36302f8926f7fdc6087af5d20b417d0cf103ea6 $@.tmp | sha256sum -c -
	mv $@.tmp $@

build/selector: src/catalog.hpp src/controls.hpp build/json.hpp
	$(CXX) -std=c++17 -O2 -Ibuild -DLIST_ONLY -x c++ $< -o $@

build/demo: src/demo.c Makefile
	mkdir -p build
	$(CROSS_COMPILE)gcc -Wall -Wextra $(ARM) $< -o $@
	$(CROSS_COMPILE)strip $@

cabinet: build/json.hpp build/first-boot build/demo
	test -n "$(BOARD_SYSROOT)"
	$(CROSS_COMPILE)g++ -Wno-psabi -std=c++17 $(ARM) -Ibuild -static-libstdc++ -static-libgcc src/menu.cpp $(LINK) -lSDL2 -lSDL2_image -lSDL2_ttf -o build/menu
	$(CROSS_COMPILE)gcc $(ARM) src/volkeys.c $(LINK) -lasound -o build/volkeys
	$(CROSS_COMPILE)strip build/menu build/volkeys

.PHONY: test-panel test-content
test-content:
	test -n "$(LIBROOT)" && test -n "$(QEMU_ARM)"
	python3 tests/rom_lifetime.py

test-panel: build/json.hpp
	test -n "$(BOARD_SYSROOT)" && test -n "$(LIBROOT)" && test -n "$(QEMU_ARM)"
	$(CROSS_COMPILE)g++ -Wno-psabi -std=c++17 $(ARM) -Ibuild -Isrc -static-libstdc++ -static-libgcc tests/panel.cpp $(LINK) -lSDL2 -lSDL2_image -lSDL2_ttf -o build/panel
	python3 tests/panel.py
