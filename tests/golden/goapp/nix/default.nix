{ lib, stdenv, fetchurl, buildGoModule }:

buildGoModule {
  pname = "goapp";
  version = "1.4.2";

  src = fetchurl {
    url = "https://example.org/goapp/archive/v1.4.2.tar.gz";
    hash = lib.fakeHash;
  };

  vendorHash = "sha256-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=";

  meta = {
    description = "Tail log files over HTTP";
    homepage = "https://example.org/goapp";
    license = lib.licenses.mit;
    mainProgram = "goapp";
    platforms = lib.platforms.unix;
  };
}
