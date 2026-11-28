


INDIR=./src
OUTDIR=./out

# output dir prefix
MODESTPREFIX=$(OUTDIR)/modest
CPREFIX=$(OUTDIR)/c
LLVMPREFIX = $(OUTDIR)/llvm
C_OPTIONS = -std=c11 -Wall -Wextra -pedantic -Wno-unused-variable -Wno-unused-parameter


test: Modest LLVM C


Modest:
	modest -o $(MODESTPREFIX)/client -mbackend=modest $(INDIR)/client.modest
	modest -o $(MODESTPREFIX)/server -mbackend=modest $(INDIR)/server.modest


LLVM:
	modest -o $(LLVMPREFIX)/client -mbackend=llvm $(INDIR)/client.modest
	modest -o $(LLVMPREFIX)/server -mbackend=llvm $(INDIR)/server.modest
	clang -oclient $(LLVMPREFIX)/client.ll
	clang -oserver $(LLVMPREFIX)/server.ll


C:
	modest -o $(CPREFIX)/client -mbackend=c11 $(INDIR)/client.modest
	modest -o $(CPREFIX)/server -mbackend=c11 $(INDIR)/server.modest
	clang $(C_OPTIONS) -oclient $(CPREFIX)/client.c
	clang $(C_OPTIONS) -oserver $(CPREFIX)/server.c


clean:
	rm *.o

