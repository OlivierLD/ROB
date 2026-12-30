package utils.samples.Base64AtWork;

import java.io.File;
import java.io.FileOutputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.Base64;

public class v101 {

    private static final String encodedString = "data:image/gif;base64,R0lGODlhGwAQANUAAPf3+PX29vUcHPcXGBscjRcXjM/R1DIylfc4OM3O0ffh4vU7PMfJzBcXhyIij8TGysPFyRscifXg4cjKzfcYGB8fjtjY6jY2lsvN0NfY6M7Q0x8fj8nLzsbIy9zc7/8lJf/m5iYmkPUcHQAAf8bHy8TGyQAAhP8AAP///wAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACH5BAAAAAAALAAAAAAbABAAAAaRQANpSCwaj8UEo0JoNiOXTGBKDUgWgqxWAOGETGDwaONBmc8o0OfEbos63rCYjD6r2274Vz4u19NreCdvcXx0f3eChHthfX+AgoN6ciaOiIF4i5SWdYmZk4Z+nZh5hY2Ho5GaoY+epYxzomiubKunsnaktR0TDgW/vw0HFgDFxgAKCAPLzBQPGiXR0tPU1dMYQQA7";
    public static void main(String[] args) {

        // 1 - Encoding
        // https://www.lipsum.com/
        try {
            String originalInput = "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in voluptate velit esse cillum dolore eu fugiat nulla pariatur. Excepteur sint occaecat cupidatat non proident, sunt in culpa qui officia deserunt mollit anim id est laborum.";
            String encodedString = Base64.getEncoder().encodeToString(originalInput.getBytes(StandardCharsets.UTF_8));
            System.out.println("Encoded String:");
            System.out.println(encodedString);
        } catch (Exception ex) {
            ex.printStackTrace();
        }

        // 2 - Decoding
        try {
            String stringToDecode = encodedString.substring("data:image/gif;base64,".length());
            byte[] bytes = stringToDecode.getBytes();
            ByteBuffer buffer = ByteBuffer.wrap(bytes);
            // byte[] decodedBytes = Base64.getDecoder().decode(encodedString.getBytes(StandardCharsets.UTF_8.toString()));
            ByteBuffer decodedBytes = Base64.getDecoder().decode(buffer);
            // Now use it !
            System.out.println("Decoded one!");
            String newFileName = "decoded.gif";
            byte[] newBytes = decodedBytes.array();
            File outputFile = new File(newFileName);
            try (FileOutputStream outputStream = new FileOutputStream(outputFile)) {
                outputStream.write(newBytes);
                System.out.printf("See %s ... Should contain an image.\n", newFileName);
            }
        } catch (Exception ex) {
            ex.printStackTrace();
        }

    }

}