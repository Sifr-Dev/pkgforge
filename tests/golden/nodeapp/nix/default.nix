{ lib, stdenv, fetchurl, buildNpmPackage }:

buildNpmPackage {
  pname = "nodeapp";
  version = "1.0.0";

  src = fetchurl {
    url = "https://example.org/nodeapp/archive/v1.0.0.tar.gz";
    hash = lib.fakeHash;
  };

  npmDepsHash = "sha256-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=";

  meta = {
    description = "Lint markdown tables";
    homepage = "https://example.org/nodeapp";
    license = lib.licenses.mit;
    mainProgram = "nodeapp";
    platforms = lib.platforms.unix;
  };
}
