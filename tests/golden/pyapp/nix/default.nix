{ lib, stdenv, fetchurl, python3Packages }:

python3Packages.buildPythonApplication {
  pname = "pyapp";
  version = "2.1.0";

  src = fetchurl {
    url = "https://example.org/pyapp/releases/pyapp-2.1.0.tar.gz";
    hash = lib.fakeHash;
  };

  pyproject = true;
  build-system = [ python3Packages.setuptools python3Packages.wheel ];

  meta = {
    description = "Count words in text files";
    homepage = "https://example.org/pyapp";
    license = lib.licenses.mit;
    mainProgram = "pyapp";
    platforms = lib.platforms.unix;
  };
}
