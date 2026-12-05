PREFIX ?= /usr/local
DESTDIR ?=

all:
	@echo "nothing to build"

install:
	install -Dm755 greet $(DESTDIR)$(PREFIX)/bin/greet
	install -d $(DESTDIR)$(PREFIX)/share/man/man1
	gzip -9n -c greet.1 > $(DESTDIR)$(PREFIX)/share/man/man1/greet.1.gz

test:
	test "$$(./greet en Mohamed)" = "Hello, Mohamed"

.PHONY: all install test
