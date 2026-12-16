target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

declare void @llvm.dbg.declare(metadata, metadata, metadata)

; MODULE: main

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'main' --
; -- strings --
; -- endstrings --
%main_Ta = type [11 x %Int32]
@a = internal global %main_Ta zeroinitializer
define internal void @fill(ptr %0) !dbg !9 {
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %0, i8 0, %Nat32 44, i1 0), !dbg !11
	%2 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 1, !dbg !11
	store %Int32 1, ptr %2, !dbg !11
	%3 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 2, !dbg !11
	store %Int32 2, ptr %3, !dbg !11
	%4 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 3, !dbg !11
	store %Int32 3, ptr %4, !dbg !11
	%5 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 4, !dbg !11
	store %Int32 4, ptr %5, !dbg !11
	%6 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 5, !dbg !11
	store %Int32 5, ptr %6, !dbg !11
	%7 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 6, !dbg !11
	store %Int32 6, ptr %7, !dbg !11
	%8 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 7, !dbg !11
	store %Int32 7, ptr %8, !dbg !11
	%9 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 8, !dbg !11
	store %Int32 8, ptr %9, !dbg !11
	%10 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 9, !dbg !11
	store %Int32 9, ptr %10, !dbg !11
	%11 = getelementptr %main_Ta, ptr %0, %Int32 0, %Int32 10, !dbg !11
	store %Int32 10, ptr %11, !dbg !11
	ret void, !dbg !11
}

define internal %Int32 @sum(%Int32 %a, %Int32 %b) !dbg !13 {
	%1 = alloca %Int32, !dbg !14
	store %Int32 %a, ptr %1, !dbg !14
	call void @llvm.dbg.declare(metadata ptr %1, metadata !15, metadata !DIExpression()), !dbg !14
	%2 = alloca %Int32, !dbg !14
	store %Int32 %b, ptr %2, !dbg !14
	call void @llvm.dbg.declare(metadata ptr %2, metadata !16, metadata !DIExpression()), !dbg !14
	%3 = add %Int32 %a, %b, !dbg !17
	ret %Int32 %3, !dbg !17
}

define %Int32 @main() !dbg !19 {
	ret %Int32 0, !dbg !21
}

!llvm.dbg.cu = !{!1}
!llvm.module.flags = !{!2, !3}
!0 = !DIFile(filename: "main.modest", directory: "/Users/alexbalan/p/modest/examples/1/src")
!1 = distinct !DICompileUnit(language: DW_LANG_C11, file: !0, producer: "modest", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug)
!2 = !{i32 7, !"Dwarf Version", i32 4}
!3 = !{i32 2, !"Debug Info Version", i32 3}
!4 = !DIBasicType(name: "Int32", size: 32, encoding: DW_ATE_signed)
!5 = !DIDerivedType(tag: DW_TAG_typedef, name: "Int32", baseType: !4)
!6 = !DISubrange(count: 11)
!7 = !DICompositeType(tag: DW_TAG_array_type, baseType: !5, size: 352, elements: !{!6})
!8 = !DISubroutineType(types: !{!7})
!9 = distinct !DISubprogram(name: "fill", linkageName: "fill", scope: !0, file: !0, line: 14, type: !8, scopeLine: 14, flags: DIFlagPrototyped, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition, unit: !1)
!10 = !DILocation(line: 14, column: 1, scope: !9)
!11 = !DILocation(line: 15, column: 2, scope: !9)
!12 = !DISubroutineType(types: !{!5, !5, !5})
!13 = distinct !DISubprogram(name: "sum", linkageName: "sum", scope: !0, file: !0, line: 19, type: !12, scopeLine: 19, flags: DIFlagPrototyped, spFlags: DISPFlagLocalToUnit | DISPFlagDefinition, unit: !1)
!14 = !DILocation(line: 19, column: 1, scope: !13)
!15 = !DILocalVariable(name: "a", arg: 1, scope: !13, file: !0, line: 19, type: !5)
!16 = !DILocalVariable(name: "b", arg: 2, scope: !13, file: !0, line: 19, type: !5)
!17 = !DILocation(line: 20, column: 2, scope: !13)
!18 = !DISubroutineType(types: !{!5})
!19 = distinct !DISubprogram(name: "main", linkageName: "main", scope: !0, file: !0, line: 24, type: !18, scopeLine: 24, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !1)
!20 = !DILocation(line: 24, column: 1, scope: !19)
!21 = !DILocation(line: 25, column: 2, scope: !19)
