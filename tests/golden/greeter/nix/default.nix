{ lib, stdenv, fetchurl }:

stdenv.mkDerivation {
  pname = "greeter";
  version = "1.0.0";

  src = ./greeter-1.0.0.tar.gz;

  makeFlags = [ "PREFIX=${placeholder "out"}" ];

  meta = {
    description = "Print a greeting in English or Arabic";
    homepage = "https://example.org/greeter";
    license = lib.licenses.mit;
    mainProgram = "greet";
    platforms = lib.platforms.unix;
  };
}
