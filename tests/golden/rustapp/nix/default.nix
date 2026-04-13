{ lib, stdenv, fetchurl, rustPlatform }:

rustPlatform.buildRustPackage {
  pname = "rustapp";
  version = "0.3.0-rc1";

  src = fetchurl {
    url = "https://example.org/rustapp/archive/v0.3.0-rc1.tar.gz";
    hash = lib.fakeHash;
  };

  cargoHash = "sha256-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=";

  meta = {
    description = "Find duplicate files";
    homepage = "https://example.org/rustapp";
    license = lib.licenses.mit;
    mainProgram = "rustapp";
    platforms = lib.platforms.unix;
  };
}
