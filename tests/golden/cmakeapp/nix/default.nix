{ lib, stdenv, fetchurl, cmake, zlib }:

stdenv.mkDerivation {
  pname = "cmakeapp";
  version = "3.0.1";

  src = fetchurl {
    url = "https://example.org/cmakeapp/archive/3.0.1.tar.gz";
    hash = lib.fakeHash;
  };

  nativeBuildInputs = [ cmake ];

  meta = {
    description = "Convert images between formats";
    homepage = "https://example.org/cmakeapp";
    license = lib.licenses.mit;
    mainProgram = "cmakeapp";
    platforms = lib.platforms.unix;
  };
}
