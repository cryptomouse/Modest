# libgeom.dylib from Modest source, via both backends, and two clients of it:
# main (Modest) and client (C). Run: make test

INDIR = ./src
OUTDIR = ./out
CPREFIX = $(OUTDIR)/c
LLVMPREFIX = $(OUTDIR)/llvm
C_OPTIONS = -std=c11 -Wall -Wextra -pedantic -Wno-unused-variable -Wno-unused-parameter

# -install_name @rpath/... + -rpath @loader_path: the program finds
# the dylib next to itself, wherever the directory is moved
DYLIB_OPTIONS = -dynamiclib -install_name @rpath/libgeom.dylib
RPATH = -Wl,-rpath,@loader_path


.PHONY: test C LLVM clean


test: C LLVM


C:
	mkdir -p $(CPREFIX)
	modest -o $(CPREFIX)/geom -mbackend=c11 $(INDIR)/geom.modest
	modest -o $(CPREFIX)/main -mbackend=c11 $(INDIR)/main.modest
	clang $(C_OPTIONS) -fPIC $(DYLIB_OPTIONS) $(CPREFIX)/geom.c -o $(CPREFIX)/libgeom.dylib
	clang $(C_OPTIONS) $(CPREFIX)/main.c -L$(CPREFIX) -lgeom $(RPATH) -o $(CPREFIX)/main
	clang $(C_OPTIONS) -I$(CPREFIX) $(INDIR)/client.c -L$(CPREFIX) -lgeom $(RPATH) -o $(CPREFIX)/client
	$(CPREFIX)/main
	$(CPREFIX)/client


LLVM:
	mkdir -p $(LLVMPREFIX)
	modest -o $(LLVMPREFIX)/geom -mbackend=llvm $(INDIR)/geom.modest
	modest -o $(LLVMPREFIX)/main -mbackend=llvm $(INDIR)/main.modest
	clang $(DYLIB_OPTIONS) $(LLVMPREFIX)/geom.ll -o $(LLVMPREFIX)/libgeom.dylib
	clang $(LLVMPREFIX)/main.ll -L$(LLVMPREFIX) -lgeom $(RPATH) -o $(LLVMPREFIX)/main
	$(LLVMPREFIX)/main


clean:
	rm -rf $(OUTDIR)
