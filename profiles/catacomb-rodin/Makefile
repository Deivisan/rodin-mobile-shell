.PHONY: stage test
stage:
	@test -n "$(DESTDIR)" && test "$(abspath $(DESTDIR))" != "/" || { echo "non-root staging directory required" >&2; exit 2; }
	install -Dm755 catacomb-rodin "$(DESTDIR)/usr/bin/catacomb-rodin"
	install -Dm755 initrc "$(DESTDIR)/usr/share/rodin/catacomb/initrc"
	install -Dm644 panel.json "$(DESTDIR)/usr/share/rodin/catacomb/panel/config.json"
	install -Dm644 panel.css "$(DESTDIR)/usr/share/rodin/catacomb/panel/style.css"
test:
	python3 -B -m unittest discover -s tests
