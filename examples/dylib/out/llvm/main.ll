
target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.0.0"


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
%__VA_List = type i8*
declare void @llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memmove.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memset.p0.i32(i8*, i8, i32, i1)

declare i8* @llvm.stacksave()

declare void @llvm.stackrestore(i8*)


; MODULE: main

; -- print includes --
; from included ctypes64
%Str = type %Str8;
%Char = type %Char8;
%ConstChar = type %Char;
%SignedChar = type %Int8;
%UnsignedChar = type %Nat8;
%Short = type %Int16;
%UnsignedShort = type %Nat16;
%Int = type %Int32;
%UnsignedInt = type %Nat32;
%LongInt = type %Int64;
%UnsignedLongInt = type %Nat64;
%Long = type %Int64;
%UnsignedLong = type %Nat64;
%LongLong = type %Int64;
%UnsignedLongLong = type %Nat64;
%LongLongInt = type %Int64;
%UnsignedLongLongInt = type %Nat64;
%Float = type %Float32;
%Double = type %Float64;
%LongDouble = type %Float64;
%SizeT = type %UnsignedLongInt;
%SSizeT = type %LongInt;
%IntPtrT = type %Nat64;
%PtrDiffT = type %Int64;
%OffT = type %Int64;
%USecondsT = type %Nat32;
%PIDT = type %Int32;
%UIDT = type %Nat32;
%GIDT = type %Nat32;
; from included stdio
%FILE = type opaque;
%FposT = type %Nat8;
%CharStr = type %Str;
%ConstCharStr = type %CharStr;
declare %Int @fclose(%FILE* %f)
declare %Int @feof(%FILE* %f)
declare %Int @ferror(%FILE* %f)
declare %Int @fflush(%FILE* %f)
declare %Int @fgetpos(%FILE* %f, %FposT* %pos)
declare %FILE* @fopen(%ConstCharStr* %fname, %ConstCharStr* %mode)
declare %SizeT @fread(i8* %buf, %SizeT %size, %SizeT %count, %FILE* %f)
declare %SizeT @fwrite(i8* %buf, %SizeT %size, %SizeT %count, %FILE* %f)
declare %FILE* @freopen(%ConstCharStr* %fname, %ConstCharStr* %mode, %FILE* %f)
declare %Int @fseek(%FILE* %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(%FILE* %f, %FposT* %pos)
declare %LongInt @ftell(%FILE* %f)
declare %Int @remove(%ConstCharStr* %fname)
declare %Int @rename(%ConstCharStr* %old_filename, %ConstCharStr* %new_filename)
declare void @rewind(%FILE* %f)
declare void @setbuf(%FILE* %f, %CharStr* %buf)
declare %Int @setvbuf(%FILE* %f, %CharStr* %buf, %Int %mode, %SizeT %size)
declare %FILE* @tmpfile()
declare %CharStr* @tmpnam(%CharStr* %str)
declare %Int @printf(%ConstCharStr* %str, ...)
declare %Int @scanf(%ConstCharStr* %str, ...)
declare %Int @fprintf(%FILE* %f, %Str* %format, ...)
declare %Int @fscanf(%FILE* %f, %ConstCharStr* %format, ...)
declare %Int @sscanf(%ConstCharStr* %buf, %ConstCharStr* %format, ...)
declare %Int @sprintf(%CharStr* %buf, %ConstCharStr* %format, ...)
declare %Int @snprintf(%CharStr* %buf, %SizeT %size, %ConstCharStr* %format, ...)
declare %Int @vfprintf(%FILE* %f, %ConstCharStr* %format, %__VA_List %args)
declare %Int @vprintf(%ConstCharStr* %format, %__VA_List %args)
declare %Int @vsprintf(%CharStr* %str, %ConstCharStr* %format, %__VA_List %args)
declare %Int @vsnprintf(%CharStr* %str, %SizeT %n, %ConstCharStr* %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(%CharStr* %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, %ConstCharStr* %format, %__VA_List %arg)
declare %Int @fgetc(%FILE* %f)
declare %Int @fputc(%Int %char, %FILE* %f)
declare %CharStr* @fgets(%CharStr* %str, %Int %n, %FILE* %f)
declare %Int @fputs(%ConstCharStr* %str, %FILE* %f)
declare %Int @getc(%FILE* %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, %FILE* %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(%ConstCharStr* %str)
declare %Int @ungetc(%Int %char, %FILE* %f)
declare void @perror(%ConstCharStr* %str)
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"

; from import "geom"
%geom_Vec2 = type {
	%Float64,
	%Float64
};

declare %geom_Vec2 @geom_add(%geom_Vec2 %__a, %geom_Vec2 %__b)
declare %Float64 @geom_dot(%geom_Vec2 %__a, %geom_Vec2 %__b)
declare %Nat32 @geom_callCount()
declare void @geom_hello()

; end from import "geom"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [16 x i8] [i8 97, i8 100, i8 100, i8 32, i8 61, i8 32, i8 40, i8 37, i8 103, i8 44, i8 32, i8 37, i8 103, i8 41, i8 10, i8 0]
@.str2 = private constant [10 x i8] [i8 100, i8 111, i8 116, i8 32, i8 61, i8 32, i8 37, i8 103, i8 10, i8 0]
@.str3 = private constant [12 x i8] [i8 99, i8 97, i8 108, i8 108, i8 115, i8 32, i8 61, i8 32, i8 37, i8 117, i8 10, i8 0]
; -- endstrings --
define %Int @main() {
	br label %.temps
.start:
	call void @geom_hello()
	%1 = getelementptr %geom_Vec2, %geom_Vec2* %a, %Int32 0, %Int32 0
	store %Float64 1.0, %Float64* %1
	%2 = getelementptr %geom_Vec2, %geom_Vec2* %a, %Int32 0, %Int32 1
	store %Float64 2.0, %Float64* %2
	%3 = getelementptr %geom_Vec2, %geom_Vec2* %b, %Int32 0, %Int32 0
	store %Float64 3.0, %Float64* %3
	%4 = getelementptr %geom_Vec2, %geom_Vec2* %b, %Int32 0, %Int32 1
	store %Float64 4.0, %Float64* %4
	%5 = load %geom_Vec2, %geom_Vec2* %a
	%6 = load %geom_Vec2, %geom_Vec2* %b
	%7 = call %geom_Vec2 @geom_add(%geom_Vec2 %5, %geom_Vec2 %6)
	store %geom_Vec2 %7, %geom_Vec2* %s
	%8 = getelementptr %geom_Vec2, %geom_Vec2* %s, %Int32 0, %Int32 0
	%9 = load %Float64, %Float64* %8
	%10 = getelementptr %geom_Vec2, %geom_Vec2* %s, %Int32 0, %Int32 1
	%11 = load %Float64, %Float64* %10
	%12 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([16 x i8]* @.str1 to [0 x i8]*), %Float64 %9, %Float64 %11)
	%13 = load %geom_Vec2, %geom_Vec2* %a
	%14 = load %geom_Vec2, %geom_Vec2* %b
	%15 = call %Float64 @geom_dot(%geom_Vec2 %13, %geom_Vec2 %14)
	%16 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([10 x i8]* @.str2 to [0 x i8]*), %Float64 %15)
	%17 = call %Nat32 @geom_callCount()
	%18 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([12 x i8]* @.str3 to [0 x i8]*), %Nat32 %17)
	ret %Int 0
.temps:
	%a = alloca %geom_Vec2
	%b = alloca %geom_Vec2
	%s = alloca %geom_Vec2
	br label %.start
}


