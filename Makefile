QMLTESTRUNNER ?= /usr/lib/qt6/bin/qmltestrunner

.PHONY: test test-js test-python test-qml

test: test-js test-python test-qml

test-js:
	npm ci && npm test

test-python:
	python3 -m unittest discover tests/python

test-qml:
	$(QMLTESTRUNNER) -input tests/qml
