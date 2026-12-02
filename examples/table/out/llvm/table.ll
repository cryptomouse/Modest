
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


; MODULE: table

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
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(void ()* %x)
declare %Double @atof([0 x %ConstChar]* %nptr)
declare %Int @atoi([0 x %ConstChar]* %nptr)
declare %LongInt @atol([0 x %ConstChar]* %nptr)
declare i8* @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(i8* %ptr)
declare %Str* @getenv(%Str* %name)
declare %LongInt @labs(%LongInt %x)
declare %Str* @secure_getenv(%Str* %name)
declare i8* @malloc(%SizeT %size)
declare %Int @system([0 x %ConstChar]* %string)
; from included string
declare i8* @memset(i8* %mem, %Int %c, %SizeT %n)
declare i8* @memcpy(i8* %dst, i8* %src, %SizeT %len)
declare i8* @memmove(i8* %dst, i8* %src, %SizeT %n)
declare %Int @memcmp(i8* %p0, i8* %p1, %SizeT %num)
declare %SizeT @strlen([0 x %ConstChar]* %s)
declare %Int @strcmp([0 x %ConstChar]* %s1, [0 x %ConstChar]* %s2)
declare %Int @strncmp([0 x %ConstChar]* %s1, [0 x %ConstChar]* %s2, %SizeT %n)
declare [0 x %Char]* @strcpy([0 x %Char]* %dst, [0 x %ConstChar]* %src)
declare [0 x %Char]* @strncpy([0 x %Char]* %dst, [0 x %ConstChar]* %src, %SizeT %n)
declare [0 x %Char]* @strcat([0 x %Char]* %s1, [0 x %ConstChar]* %s2)
declare [0 x %Char]* @strncat([0 x %Char]* %s1, [0 x %ConstChar]* %s2, %SizeT %n)
declare [0 x %Char]* @strerror(%Int %error)
declare %SizeT @strcspn(%Str8* %str1, %Str8* %str2)
; -- end print includes --
; -- print imports 'table' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'table' --
; -- strings --
@.str1 = private constant [2 x i8] [i8 124, i8 0]
@.str2 = private constant [4 x i8] [i8 32, i8 37, i8 115, i8 0]
@.str3 = private constant [2 x i8] [i8 32, i8 0]
@.str4 = private constant [3 x i8] [i8 124, i8 10, i8 0]
@.str5 = private constant [2 x i8] [i8 43, i8 0]
@.str6 = private constant [2 x i8] [i8 45, i8 0]
@.str7 = private constant [3 x i8] [i8 43, i8 10, i8 0]
; -- endstrings --
%table_Row = type [0 x %Str8*];
%table_Table = type {
	%table_Row*,
	[0 x %table_Row]*,
	%Nat32,
	%Nat32,
	%Bool
};

define void @table_print(%table_Table* %table) {
	br label %.temps
.start:
	store %Nat32 0, %Nat32* %i
	store %Nat32 0, %Nat32* %j
	%1 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 2
	%2 = load %Nat32, %Nat32* %1
	%3 = zext %Nat32 %2 to %Size
	%4 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%5 = load %Nat32, %Nat32* %4
	%6 = zext %Nat32 %5 to %Size
	%7 = mul %Size 1, 1
	%8 = mul %Size %6, 1
	%9 = mul %Size %6, 8
	%10 = mul %Size %3, %8
	%11 = mul %Size %3, %9
	%12 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 1
	%13 = load [0 x %table_Row]*, [0 x %table_Row]** %12
	%14 = bitcast [0 x %table_Row]* %13 to [0 x [0 x %Str8*]]*
	%15 = mul %Size 1, 1
	%16 = mul %Size %6, 1
	%17 = mul %Size %6, 8
	%18 = mul %Size %3, %16
	%19 = mul %Size %3, %17
	%20 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%21 = load %Nat32, %Nat32* %20
	%22 = zext %Nat32 %21 to %Size
	%23 = mul %Size %22, 1
	%24 = mul %Size %22, 4
	%25 = alloca %Nat32, %Size %23, align 4
	%26 = mul %Size %22, 1
	%27 = mul %Size %22, 4
	%28 = trunc %Size %27 to %Nat32
	%29 = bitcast %Nat32* %25 to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %29, i8 0, %Nat32 %28, i1 0)

	;
	; calculate max length (in chars) of column
	;
; if_0
	%30 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 0
	%31 = load %table_Row*, %table_Row** %30
	%32 = icmp ne %table_Row* %31, null
	br %Bool %32 , label %then_0, label %endif_0
then_0:
	store %Nat32 0, %Nat32* %i
; while_1
	br label %again_1
again_1:
	%33 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%34 = load %Nat32, %Nat32* %i
	%35 = load %Nat32, %Nat32* %33
	%36 = icmp ult %Nat32 %34, %35
	br %Bool %36 , label %body_1, label %break_1
body_1:
	%37 = call i8* @llvm.stacksave() 
	store i8* %37, i8** %.tmp3
	%38 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 0
	%39 = load %table_Row*, %table_Row** %38
	%40 = load %Nat32, %Nat32* %i
	%41 = bitcast %Nat32 %40 to %Nat32
	%42 = getelementptr %table_Row, %table_Row* %39, %Int32 0, %Nat32 %41
	%43 = load %Str8*, %Str8** %42
	%44 = call %SizeT @strlen(%Str8* %43)
	%45 = trunc %SizeT %44 to %Nat32
; if_1
	%46 = load %Nat32, %Nat32* %i
	%47 = zext %Nat32 %46 to %Size
	%48 = mul %Size %47, 1
	%49 = add %Size 0, %48
	%50 = trunc %Size %49 to %Nat32
	%51 = getelementptr %Nat32, [0 x %Nat32]* %25, %Nat32 %50
	%52 = load %Nat32, %Nat32* %51
	%53 = icmp ugt %Nat32 %45, %52
	br %Bool %53 , label %then_1, label %endif_1
then_1:
	%54 = load %Nat32, %Nat32* %i
	%55 = zext %Nat32 %54 to %Size
	%56 = mul %Size %55, 1
	%57 = add %Size 0, %56
	%58 = trunc %Size %57 to %Nat32
	%59 = getelementptr %Nat32, [0 x %Nat32]* %25, %Nat32 %58
	store %Nat32 %45, %Nat32* %59
	br label %endif_1
endif_1:
	%60 = load %Nat32, %Nat32* %i
	%61 = add %Nat32 %60, 1
	store %Nat32 %61, %Nat32* %i
	%62 = load i8*, i8** %.tmp3
	call void @llvm.stackrestore(i8* %62)
	br label %again_1
break_1:
	br label %endif_0
endif_0:
	store %Nat32 0, %Nat32* %i
; while_2
	br label %again_2
again_2:
	%63 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 2
	%64 = load %Nat32, %Nat32* %i
	%65 = load %Nat32, %Nat32* %63
	%66 = icmp ult %Nat32 %64, %65
	br %Bool %66 , label %body_2, label %break_2
body_2:
	%67 = call i8* @llvm.stacksave() 
	store i8* %67, i8** %.tmp4
	store %Nat32 0, %Nat32* %j
; while_3
	br label %again_3
again_3:
	%68 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%69 = load %Nat32, %Nat32* %j
	%70 = load %Nat32, %Nat32* %68
	%71 = icmp ult %Nat32 %69, %70
	br %Bool %71 , label %body_3, label %break_3
body_3:
	%72 = call i8* @llvm.stacksave() 
	store i8* %72, i8** %.tmp5
	%73 = load %Nat32, %Nat32* %i
	%74 = load %Nat32, %Nat32* %j
	%75 = zext %Nat32 %73 to %Size
	%76 = mul %Size 1, 1
	%77 = mul %Size %6, 1
	%78 = mul %Size %6, 8
	%79 = mul %Size %75, %77
	%80 = add %Size 0, %79
	%81 = zext %Nat32 %74 to %Size
	%82 = mul %Size 1, 1
	%83 = mul %Size %81, 1
	%84 = add %Size %80, %83
	%85 = trunc %Size %84 to %Nat32
	%86 = getelementptr %Str8*, [0 x [0 x %Str8*]]* %14, %Nat32 %85
	%87 = load %Str8*, %Str8** %86
	%88 = call %SizeT @strlen(%Str8* %87)
	%89 = trunc %SizeT %88 to %Nat32
; if_2
	%90 = load %Nat32, %Nat32* %j
	%91 = zext %Nat32 %90 to %Size
	%92 = mul %Size %91, 1
	%93 = add %Size 0, %92
	%94 = trunc %Size %93 to %Nat32
	%95 = getelementptr %Nat32, [0 x %Nat32]* %25, %Nat32 %94
	%96 = load %Nat32, %Nat32* %95
	%97 = icmp ugt %Nat32 %89, %96
	br %Bool %97 , label %then_2, label %endif_2
then_2:
	%98 = load %Nat32, %Nat32* %j
	%99 = zext %Nat32 %98 to %Size
	%100 = mul %Size %99, 1
	%101 = add %Size 0, %100
	%102 = trunc %Size %101 to %Nat32
	%103 = getelementptr %Nat32, [0 x %Nat32]* %25, %Nat32 %102
	store %Nat32 %89, %Nat32* %103
	br label %endif_2
endif_2:
	%104 = load %Nat32, %Nat32* %j
	%105 = add %Nat32 %104, 1
	store %Nat32 %105, %Nat32* %j
	%106 = load i8*, i8** %.tmp5
	call void @llvm.stackrestore(i8* %106)
	br label %again_3
break_3:
	%107 = load %Nat32, %Nat32* %i
	%108 = add %Nat32 %107, 1
	store %Nat32 %108, %Nat32* %i
	%109 = load i8*, i8** %.tmp4
	call void @llvm.stackrestore(i8* %109)
	br label %again_2
break_2:
	store %Nat32 0, %Nat32* %i
; while_4
	br label %again_4
again_4:
	%110 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%111 = load %Nat32, %Nat32* %i
	%112 = load %Nat32, %Nat32* %110
	%113 = icmp ult %Nat32 %111, %112
	br %Bool %113 , label %body_4, label %break_4
body_4:
	%114 = call i8* @llvm.stacksave() 
	store i8* %114, i8** %.tmp6
	%115 = load %Nat32, %Nat32* %i
	%116 = zext %Nat32 %115 to %Size
	%117 = mul %Size %116, 1
	%118 = add %Size 0, %117
	%119 = trunc %Size %118 to %Nat32
	%120 = getelementptr %Nat32, [0 x %Nat32]* %25, %Nat32 %119
	%121 = load %Nat32, %Nat32* %i
	%122 = zext %Nat32 %121 to %Size
	%123 = mul %Size %122, 1
	%124 = add %Size 0, %123
	%125 = trunc %Size %124 to %Nat32
	%126 = getelementptr %Nat32, [0 x %Nat32]* %25, %Nat32 %125
	%127 = load %Nat32, %Nat32* %126
	%128 = add %Nat32 %127, 2
	store %Nat32 %128, %Nat32* %120
	%129 = load %Nat32, %Nat32* %i
	%130 = add %Nat32 %129, 1
	store %Nat32 %130, %Nat32* %i
	%131 = load i8*, i8** %.tmp6
	call void @llvm.stackrestore(i8* %131)
	br label %again_4
break_4:

	;
	; print table
	;
	%132 = bitcast [0 x %Nat32]* %25 to [0 x %Nat32]*
	%133 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%134 = load %Nat32, %Nat32* %133
	call void @separator([0 x %Nat32]* %132, %Nat32 %134)
; if_3
	%135 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 0
	%136 = load %table_Row*, %table_Row** %135
	%137 = icmp ne %table_Row* %136, null
	br %Bool %137 , label %then_3, label %endif_3
then_3:
	%138 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 0
	%139 = load %table_Row*, %table_Row** %138
	%140 = bitcast [0 x %Nat32]* %25 to [0 x %Nat32]*
	%141 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%142 = load %Nat32, %Nat32* %141
	call void @printRow(%table_Row* %139, [0 x %Nat32]* %140, %Nat32 %142)
	%143 = bitcast [0 x %Nat32]* %25 to [0 x %Nat32]*
	%144 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%145 = load %Nat32, %Nat32* %144
	call void @separator([0 x %Nat32]* %143, %Nat32 %145)
	br label %endif_3
endif_3:
	store %Nat32 0, %Nat32* %i
; while_5
	br label %again_5
again_5:
	%146 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 2
	%147 = load %Nat32, %Nat32* %i
	%148 = load %Nat32, %Nat32* %146
	%149 = icmp ult %Nat32 %147, %148
	br %Bool %149 , label %body_5, label %break_5
body_5:
	%150 = call i8* @llvm.stacksave() 
	store i8* %150, i8** %.tmp7
	%151 = load %Nat32, %Nat32* %i
	%152 = zext %Nat32 %151 to %Size
	%153 = mul %Size 1, 1
	%154 = mul %Size %6, 1
	%155 = mul %Size %6, 8
	%156 = mul %Size %152, %154
	%157 = add %Size 0, %156
	%158 = trunc %Size %157 to %Nat32
	%159 = getelementptr %Str8*, [0 x [0 x %Str8*]]* %14, %Nat32 %158
	%160 = bitcast [0 x %Str8*]* %159 to [0 x %Str8*]*
	%161 = bitcast [0 x %Nat32]* %25 to [0 x %Nat32]*
	%162 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%163 = load %Nat32, %Nat32* %162
	call void @printRow([0 x %Str8*]* %160, [0 x %Nat32]* %161, %Nat32 %163)
; if_4
	%164 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 4
	%165 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 2
	%166 = load %Nat32, %Nat32* %165
	%167 = sub %Nat32 %166, 1
	%168 = load %Nat32, %Nat32* %i
	%169 = icmp ult %Nat32 %168, %167
	%170 = load %Bool, %Bool* %164
	%171 = and %Bool %170, %169
	br %Bool %171 , label %then_4, label %endif_4
then_4:
	%172 = bitcast [0 x %Nat32]* %25 to [0 x %Nat32]*
	%173 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%174 = load %Nat32, %Nat32* %173
	call void @separator([0 x %Nat32]* %172, %Nat32 %174)
	br label %endif_4
endif_4:
	%175 = load %Nat32, %Nat32* %i
	%176 = add %Nat32 %175, 1
	store %Nat32 %176, %Nat32* %i
	%177 = load i8*, i8** %.tmp7
	call void @llvm.stackrestore(i8* %177)
	br label %again_5
break_5:
	%178 = bitcast [0 x %Nat32]* %25 to [0 x %Nat32]*
	%179 = getelementptr %table_Table, %table_Table* %table, %Int32 0, %Int32 3
	%180 = load %Nat32, %Nat32* %179
	call void @separator([0 x %Nat32]* %178, %Nat32 %180)
	ret void
.temps:
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	%.tmp3 = alloca i8*
	%.tmp4 = alloca i8*
	%.tmp5 = alloca i8*
	%.tmp6 = alloca i8*
	%.tmp7 = alloca i8*
	br label %.start
}

define internal void @printRow([0 x %Str8*]* %raw_row, [0 x %Nat32]* %sz, %Nat32 %nCols) {
	br label %.temps
.start:
	%1 = zext %Nat32 %nCols to %Size
	%2 = mul %Size 1, 1
	%3 = mul %Size %1, 1
	%4 = mul %Size %1, 8
	%5 = bitcast [0 x %Str8*]* %raw_row to [0 x %Str8*]*
	%6 = mul %Size 1, 1
	%7 = mul %Size %1, 1
	%8 = mul %Size %1, 8
	store %Nat32 0, %Nat32* %j
; while_1
	br label %again_1
again_1:
	%9 = load %Nat32, %Nat32* %j
	%10 = icmp ult %Nat32 %9, %nCols
	br %Bool %10 , label %body_1, label %break_1
body_1:
	%11 = call i8* @llvm.stacksave() 
	store i8* %11, i8** %.tmp2
	%12 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([2 x i8]* @.str1 to [0 x i8]*))
	%13 = load %Nat32, %Nat32* %j
	%14 = zext %Nat32 %13 to %Size
	%15 = mul %Size 1, 1
	%16 = mul %Size %14, 1
	%17 = add %Size 0, %16
	%18 = trunc %Size %17 to %Nat32
	%19 = getelementptr %Str8*, [0 x %Str8*]* %5, %Nat32 %18
	%20 = load %Str8*, %Str8** %19
	%21 = call %SizeT @strlen(%Str8* %20)
	%22 = trunc %SizeT %21 to %Nat32
	store %Nat32 %22, %Nat32* %len
; if_0
	%23 = getelementptr %Str8, %Str8* %20, %Int32 0, %Int32 0
	%24 = load %Char8, %Char8* %23
	%25 = icmp ne %Char8 %24, 0
	br %Bool %25 , label %then_0, label %endif_0
then_0:
	%26 = load %Nat32, %Nat32* %len
	%27 = add %Nat32 %26, 1
	store %Nat32 %27, %Nat32* %len
	%28 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([4 x i8]* @.str2 to [0 x i8]*), %Str8* %20)
	br label %endif_0
endif_0:
	store %Nat32 0, %Nat32* %k
; while_2
	br label %again_2
again_2:
	%29 = load %Nat32, %Nat32* %j
	%30 = bitcast %Nat32 %29 to %Nat32
	%31 = getelementptr [0 x %Nat32], [0 x %Nat32]* %sz, %Int32 0, %Nat32 %30
	%32 = load %Nat32, %Nat32* %31
	%33 = load %Nat32, %Nat32* %len
	%34 = sub %Nat32 %32, %33
	%35 = load %Nat32, %Nat32* %k
	%36 = icmp ult %Nat32 %35, %34
	br %Bool %36 , label %body_2, label %break_2
body_2:
	%37 = call i8* @llvm.stacksave() 
	store i8* %37, i8** %.tmp5
	%38 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([2 x i8]* @.str3 to [0 x i8]*))
	%39 = load %Nat32, %Nat32* %k
	%40 = add %Nat32 %39, 1
	store %Nat32 %40, %Nat32* %k
	%41 = load i8*, i8** %.tmp5
	call void @llvm.stackrestore(i8* %41)
	br label %again_2
break_2:
	%42 = load %Nat32, %Nat32* %j
	%43 = add %Nat32 %42, 1
	store %Nat32 %43, %Nat32* %j
	%44 = load i8*, i8** %.tmp2
	call void @llvm.stackrestore(i8* %44)
	br label %again_1
break_1:
	%45 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([3 x i8]* @.str4 to [0 x i8]*))
	ret void
.temps:
	%j = alloca %Nat32, align 4
	%.tmp2 = alloca i8*
	%len = alloca %Nat32, align 4
	%k = alloca %Nat32, align 4
	%.tmp5 = alloca i8*
	br label %.start
}

define internal void @separator([0 x %Nat32]* %sz, %Nat32 %n) {
	br label %.temps
.start:
	store %Nat32 0, %Nat32* %i
; while_1
	br label %again_1
again_1:
	%1 = load %Nat32, %Nat32* %i
	%2 = icmp ult %Nat32 %1, %n
	br %Bool %2 , label %body_1, label %break_1
body_1:
	%3 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([2 x i8]* @.str5 to [0 x i8]*))
	store %Nat32 0, %Nat32* %j
; while_2
	br label %again_2
again_2:
	%4 = load %Nat32, %Nat32* %i
	%5 = bitcast %Nat32 %4 to %Nat32
	%6 = getelementptr [0 x %Nat32], [0 x %Nat32]* %sz, %Int32 0, %Nat32 %5
	%7 = load %Nat32, %Nat32* %j
	%8 = load %Nat32, %Nat32* %6
	%9 = icmp ult %Nat32 %7, %8
	br %Bool %9 , label %body_2, label %break_2
body_2:
	%10 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([2 x i8]* @.str6 to [0 x i8]*))
	%11 = load %Nat32, %Nat32* %j
	%12 = add %Nat32 %11, 1
	store %Nat32 %12, %Nat32* %j
	br label %again_2
break_2:
	%13 = load %Nat32, %Nat32* %i
	%14 = add %Nat32 %13, 1
	store %Nat32 %14, %Nat32* %i
	br label %again_1
break_1:
	%15 = call %Int (%ConstCharStr*, ...) @printf(%ConstCharStr* bitcast ([3 x i8]* @.str7 to [0 x i8]*))
	ret void
.temps:
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	br label %.start
}


