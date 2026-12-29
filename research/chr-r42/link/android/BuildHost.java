class BuildHost {
 public static void main(String[] args) throws Exception {
  javax.tools.JavaCompiler compiler=javax.tools.ToolProvider.getSystemJavaCompiler();
  int rc=compiler.run(null,System.out,System.err,args);
  if (rc != 0) System.exit(rc);
 }
}
