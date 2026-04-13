class Nodeapp < Formula
  desc "Lint markdown tables"
  homepage "https://example.org/nodeapp"
  url "https://example.org/nodeapp/archive/v1.0.0.tar.gz"
  sha256 "0000000000000000000000000000000000000000000000000000000000000000"
  license "MIT"

  depends_on "node" => :build

  def install
    system "npm", "install", *std_npm_args
    bin.install_symlink Dir["#{libexec}/bin/*"]
  end

  test do
    assert_predicate bin/"nodeapp", :exist?
  end
end
